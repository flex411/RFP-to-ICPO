"""DOCX Export Engine — clones master template and injects proposal data.

Strategy: copy the master DOCX byte-for-byte, then open with python-docx and
REPLACE placeholder content in-place.  Never delete document sections, headers,
footers, or images.  Always use styles already defined in the template.
"""

import io
import json
import shutil
import tempfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from sqlalchemy.orm import Session, joinedload

from app.models.proposal import Proposal
from app.models.discipline import DisciplineSection, DisciplineScopeParagraph
from app.models.proposal_scope import ProposalScopeLine

MASTER_TEMPLATE = (
    Path(__file__).resolve().parent.parent.parent
    / "reference"
    / "BE-North Proposal Long Form - DRAFT.docx"
)


# ---------------------------------------------------------------------------
#  JSON helpers (fee_data and exclusions are stored as JSON strings in SQLite)
# ---------------------------------------------------------------------------

def _parse_json(raw):
    """Parse a JSON string from the DB, returning an empty dict/list on failure."""
    if raw is None:
        return {}
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except (ValueError, TypeError):
            return {}
    return raw


def _get_total_fee(section: DisciplineSection) -> float:
    fd = _parse_json(section.fee_data)
    if not isinstance(fd, dict):
        return 0.0
    if section.fee_format == "phase_breakdown":
        phases = fd["phases"] if isinstance(fd.get("phases"), dict) else fd
        return sum(
            float(phases.get(k, 0))
            for k in ("SD", "DD", "CD", "CA", "Comm", "BN", "sd", "dd", "cd", "ca", "comm", "bn")
        )
    elif section.fee_format == "total_only":
        return float(fd.get("total", 0))
    elif section.fee_format == "lump_sum":
        return float(fd.get("amount", 0))
    return 0.0


def _get_phase_fees(section: DisciplineSection) -> dict:
    """Return {SD, DD, CD, BN, CA} floats for a phase_breakdown section."""
    fd = _parse_json(section.fee_data)
    if not isinstance(fd, dict):
        fd = {}
    phases = fd["phases"] if isinstance(fd.get("phases"), dict) else fd
    result = {}
    for key in ("SD", "DD", "CD", "BN", "CA"):
        result[key] = float(phases.get(key, phases.get(key.lower(), 0)))
    return result


# ---------------------------------------------------------------------------
#  Paragraph helpers — work at the python-docx / lxml level
# ---------------------------------------------------------------------------

def _has_section_break(para):
    """True if the paragraph carries a w:sectPr (section break)."""
    pPr = para._element.find(qn("w:pPr"))
    if pPr is not None:
        return pPr.find(qn("w:sectPr")) is not None
    return False


def _remove_paragraph(para):
    """Remove a paragraph element from the document body."""
    elem = para._element
    parent = elem.getparent()
    if parent is not None:
        parent.remove(elem)


def _safe_remove(para):
    """Remove paragraph, or clear its text if it carries a section break."""
    if _has_section_break(para):
        # Keep the element (preserves section properties), just clear text
        for run in list(para.runs):
            run._element.getparent().remove(run._element)
    else:
        _remove_paragraph(para)


def _set_text(para, text):
    """Replace paragraph text, preserving the first run's character formatting."""
    if para.runs:
        para.runs[0].text = text
        for run in list(para.runs[1:]):
            run._element.getparent().remove(run._element)
    else:
        para.text = text


def _insert_after(doc, ref_para, text, style_name):
    """Create a new paragraph right after *ref_para* with the given style."""
    new_p = doc.add_paragraph()
    new_p.text = text
    try:
        new_p.style = doc.styles[style_name]
    except KeyError:
        new_p.style = doc.styles["Normal"]
    # addnext detaches from current position and re-inserts as next sibling
    ref_para._element.addnext(new_p._element)
    return new_p


def _set_cell_text(cell, text):
    """Set cell text while preserving the first paragraph's style/run format."""
    if cell.paragraphs:
        p = cell.paragraphs[0]
        if p.runs:
            p.runs[0].text = text
            for run in list(p.runs[1:]):
                run._element.getparent().remove(run._element)
        else:
            p.text = text
        for extra in list(cell.paragraphs[1:]):
            extra._element.getparent().remove(extra._element)
    else:
        cell.text = text


# ---------------------------------------------------------------------------
#  Scope / summary extraction from DisciplineSection
# ---------------------------------------------------------------------------

def _get_service_summary(section):
    """Return the 'Service Summary' scope paragraph text (or '')."""
    for item in section.scope_paragraphs:
        if not item.is_included:
            continue
        sp = item.scope_paragraph
        if sp and sp.title and "service summary" in sp.title.lower():
            return item.override_text or sp.body_text or ""
    return ""


def _get_scope_items(section):
    """Return ordered scope items (title, text) excluding Service Summary."""
    items = sorted(section.scope_paragraphs, key=lambda sp: sp.order_index)
    result = []
    for item in items:
        if not item.is_included:
            continue
        sp = item.scope_paragraph
        title = sp.title if sp else ""
        if title and "service summary" in title.lower():
            continue
        text = item.override_text or (sp.body_text if sp else "")
        result.append({"title": title, "text": text})
    return result


def _insert_body_lines(doc, ref, text):
    """Insert lines of *text* after *ref*, using Bullets style for bullet lines.

    Returns the last inserted paragraph (or *ref* if nothing was inserted).
    """
    for line in text.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith(("\u2022", "-", "\u00b7", "\u2013")):
            line = line.lstrip("\u2022-\u00b7\u2013 ").strip()
            ref = _insert_after(doc, ref, line, "Bullets")
        else:
            ref = _insert_after(doc, ref, line, "Normal")
    return ref


# ---------------------------------------------------------------------------
#  Main export function
# ---------------------------------------------------------------------------

def generate_proposal_docx(db: Session, proposal_id: int) -> bytes:
    """Generate a DOCX for the given proposal, returning the file as bytes."""

    proposal = (
        db.query(Proposal)
        .options(
            joinedload(Proposal.lead_office),
            joinedload(Proposal.lead_contact),
            joinedload(Proposal.discipline_sections)
            .joinedload(DisciplineSection.office),
            joinedload(Proposal.discipline_sections)
            .joinedload(DisciplineSection.scope_paragraphs)
            .joinedload(DisciplineScopeParagraph.scope_paragraph),
            joinedload(Proposal.general_scope_lines),
        )
        .filter(Proposal.id == proposal_id)
        .first()
    )
    if not proposal:
        raise ValueError(f"Proposal {proposal_id} not found")

    # ── Clone the master template byte-for-byte ───────────────────
    tmp = tempfile.NamedTemporaryFile(suffix=".docx", delete=False)
    tmp.close()
    shutil.copy2(str(MASTER_TEMPLATE), tmp.name)
    doc = Document(tmp.name)

    submitted = sorted(
        [s for s in proposal.discipline_sections if s.status == "submitted"],
        key=lambda s: s.discipline,
    )

    # Snapshot paragraph object references (stable across insertions/removals)
    paras = list(doc.paragraphs)

    # ── 0. Remove ALL yellow highlighting from template ─────────
    from docx.enum.text import WD_COLOR_INDEX
    for para in doc.paragraphs:
        for run in para.runs:
            if run.font.highlight_color == WD_COLOR_INDEX.YELLOW:
                run.font.highlight_color = None

    # ── 1. Cover page placeholders ────────────────────────────────
    # Para [0]: "Multi-Disciplinary Proposal For" → append project name
    _set_text(paras[0], f"Multi-Disciplinary Proposal For")

    # Para [1]: Project Name (was "Client Name" placeholder)
    _set_text(paras[1], proposal.project_name or proposal.title or "")

    # Para [2]: Date
    date_str = ""
    if proposal.sent_at:
        date_str = proposal.sent_at.strftime("%B %d, %Y")
    elif proposal.created_at:
        date_str = proposal.created_at.strftime("%B %d, %Y")
    if date_str:
        _set_text(paras[2], date_str)

    # Para [5]: "Prepared For" label stays, insert client name after it
    # Para [6] has whitespace/newlines — replace with client name
    _set_text(paras[6], proposal.client_name or "")

    # Para [16]: Cover letter salutation
    _set_text(paras[16], f"Dear {proposal.client_name or 'Client'},")

    # ── 2. Cover letter — discipline bullet list (paras 18-26) ────
    # Insert new bullets for participating disciplines after para 17
    ref = paras[17]
    for section in submitted:
        ref = _insert_after(doc, ref, section.discipline, "Bullets")
    # Remove old template bullets
    for p in paras[18:27]:
        _safe_remove(p)

    # ── 3. Cover letter — signature block (paras 30-31) ──────────
    if proposal.lead_contact:
        _set_text(paras[30], proposal.lead_contact.name)
        _set_text(paras[31], proposal.lead_contact.role or "")

    # ── 4. Project Understanding (paras 34-35) ────────────────────
    desc = (proposal.project_description or "").strip()
    lines = [l.strip() for l in desc.split("\n") if l.strip()] if desc else []

    if lines:
        _set_text(paras[34], lines[0])
        if len(lines) > 1:
            _set_text(paras[35], lines[1])
            desc_end = paras[35]
            for line in lines[2:]:
                desc_end = _insert_after(doc, desc_end, line, "Bullets")
        else:
            _safe_remove(paras[35])
            desc_end = paras[34]
    else:
        _safe_remove(paras[34])
        _safe_remove(paras[35])
        desc_end = paras[33]  # fall back to heading

    # ── 5. Service summaries (paras 36-76) ────────────────────────
    # Insert summaries for participating disciplines
    ref = desc_end
    for section in submitted:
        summary = _get_service_summary(section)
        if not summary:
            continue
        ref = _insert_after(doc, ref, section.discipline, "Normal")
        ref = _insert_body_lines(doc, ref, summary)

    # Remove old template summaries
    for p in paras[36:77]:
        _safe_remove(p)

    # ── 6. Fee tables ─────────────────────────────────────────────
    # Table 0: Phase breakdown (cols: discipline, SD, DD, CD, CA, Comm, Total)
    table0 = doc.tables[0]
    data_rows_0 = list(table0.rows[1:])  # skip header
    row_idx = 0
    grand_phases = {"SD": 0.0, "DD": 0.0, "CD": 0.0, "BN": 0.0, "CA": 0.0}

    for section in submitted:
        if section.fee_format != "phase_breakdown":
            continue
        phases = _get_phase_fees(section)
        if row_idx >= len(data_rows_0):
            break
        cells = data_rows_0[row_idx].cells
        _set_cell_text(cells[0], section.discipline)
        row_total = 0.0
        for i, key in enumerate(("SD", "DD", "CD", "BN", "CA")):
            val = phases[key]
            _set_cell_text(cells[i + 1], f"${val:,.0f}" if val else "")
            row_total += val
            grand_phases[key] += val
        _set_cell_text(cells[6], f"${row_total:,.0f}")
        row_idx += 1

    # Total row in table 0
    if row_idx < len(data_rows_0):
        cells = data_rows_0[row_idx].cells
        _set_cell_text(cells[0], "Total")
        grand = sum(grand_phases.values())
        for i, key in enumerate(("SD", "DD", "CD", "BN", "CA")):
            _set_cell_text(cells[i + 1], f"${grand_phases[key]:,.0f}")
        _set_cell_text(cells[6], f"${grand:,.0f}")
        row_idx += 1

    # Remove unused rows
    for row in data_rows_0[row_idx:]:
        row._element.getparent().remove(row._element)

    # Table 1: All-discipline totals (cols: discipline, total)
    table1 = doc.tables[1]
    data_rows_1 = list(table1.rows[1:])
    row_idx = 0
    grand_total = 0.0

    for section in submitted:
        total = _get_total_fee(section)
        grand_total += total
        if row_idx >= len(data_rows_1):
            break
        cells = data_rows_1[row_idx].cells
        _set_cell_text(cells[0], section.discipline)
        _set_cell_text(cells[1], f"${total:,.0f}")
        row_idx += 1

    # Total row in table 1
    if row_idx < len(data_rows_1):
        cells = data_rows_1[row_idx].cells
        _set_cell_text(cells[0], "Total")
        _set_cell_text(cells[1], f"${grand_total:,.0f}")
        row_idx += 1

    for row in data_rows_1[row_idx:]:
        row._element.getparent().remove(row._element)

    # ── 7. Scope of Services (paras 100-299) ──────────────────────
    # Insert new scope content after para 99 (Heading 2)
    ref = paras[99]

    # General scope lines (before discipline-specific scope)
    if proposal.general_scope_lines:
        ref = _insert_after(doc, ref, "General Scope of Services", "Heading 3")
        for gs_line in proposal.general_scope_lines:
            ref = _insert_after(doc, ref, gs_line.body_text, "Bullets")

    for section in submitted:
        scope_items = _get_scope_items(section)
        exclusions = _parse_json(section.exclusions)
        if not isinstance(exclusions, list):
            exclusions = []

        if not scope_items and not exclusions:
            continue

        # Discipline heading
        ref = _insert_after(doc, ref, section.discipline, "Heading 3")

        # Group scope items by phase, emit phase heading once
        current_phase = None
        for item in scope_items:
            phase = item["title"] or ""
            if phase and phase != current_phase:
                current_phase = phase
                ref = _insert_after(doc, ref, phase, "Heading 4")
            if item["text"]:
                ref = _insert_after(doc, ref, item["text"], "Bullets")

        # Exclusions under a Heading 4 within this discipline
        if exclusions:
            ref = _insert_after(doc, ref, "Exclusions", "Heading 4")
            for ex in exclusions:
                ref = _insert_after(doc, ref, str(ex), "Bullets")

    # Remove old template scope paragraphs
    for p in paras[100:300]:
        _safe_remove(p)

    # ── 8. Terms & Conditions — kept as-is from the template ──────
    # (paras 300+ are untouched)

    # ── Save to bytes ─────────────────────────────────────────────
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)

    Path(tmp.name).unlink(missing_ok=True)
    return buf.getvalue()
