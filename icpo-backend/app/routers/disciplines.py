from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.proposal import Proposal
from app.models.discipline import DisciplineSection, DisciplineScopeParagraph
from app.models.scope import ScopeParagraph
from app.models.audit import AuditLog

router = APIRouter(tags=["disciplines"])
templates = Jinja2Templates(directory="app/templates")


def require_login(request: Request):
    if not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=302)
    return None


def _audit(db: Session, proposal_id: int, user_id: int, action: str, details: dict | None = None):
    db.add(AuditLog(proposal_id=proposal_id, user_id=user_id, action=action, details=details))
    db.commit()


# ---------- INVITE ----------
@router.post("/proposals/{proposal_id}/disciplines/invite", response_class=HTMLResponse)
async def discipline_invite(
    request: Request,
    proposal_id: int,
    office_id: int = Form(...),
    discipline: str = Form(...),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        return RedirectResponse("/proposals", status_code=302)

    section = DisciplineSection(
        proposal_id=proposal_id,
        office_id=office_id,
        discipline=discipline,
        status="invited",
    )
    db.add(section)
    db.commit()
    db.refresh(section)

    # Pre-populate default scope paragraphs
    defaults = (
        db.query(ScopeParagraph)
        .filter(ScopeParagraph.discipline == discipline, ScopeParagraph.is_default == True)
        .order_by(ScopeParagraph.id)
        .all()
    )
    for idx, sp in enumerate(defaults):
        db.add(DisciplineScopeParagraph(
            discipline_section_id=section.id,
            scope_paragraph_id=sp.id,
            order_index=idx,
            is_included=True,
        ))
    db.commit()

    _audit(db, proposal_id, request.session["user_id"], "discipline_invited",
           {"discipline": discipline, "office_id": office_id})

    return RedirectResponse(f"/proposals/{proposal_id}?tab=disciplines", status_code=302)


# ---------- ACCEPT ----------
@router.post("/disciplines/{section_id}/accept", response_class=HTMLResponse)
async def discipline_accept(request: Request, section_id: int, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        return RedirectResponse("/proposals", status_code=302)

    section.status = "accepted"
    db.commit()

    _audit(db, section.proposal_id, request.session["user_id"], "discipline_accepted",
           {"discipline": section.discipline, "section_id": section_id})

    return RedirectResponse(f"/proposals/{section.proposal_id}?tab=disciplines", status_code=302)


# ---------- DECLINE ----------
@router.post("/disciplines/{section_id}/decline", response_class=HTMLResponse)
async def discipline_decline(request: Request, section_id: int, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        return RedirectResponse("/proposals", status_code=302)

    section.status = "declined"
    db.commit()

    _audit(db, section.proposal_id, request.session["user_id"], "discipline_declined",
           {"discipline": section.discipline, "section_id": section_id})

    return RedirectResponse(f"/proposals/{section.proposal_id}?tab=disciplines", status_code=302)


# ---------- EDIT PAGE ----------
@router.get("/disciplines/{section_id}/edit", response_class=HTMLResponse)
async def discipline_edit(request: Request, section_id: int, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    section = (
        db.query(DisciplineSection)
        .options(
            joinedload(DisciplineSection.office),
            joinedload(DisciplineSection.proposal),
            joinedload(DisciplineSection.scope_paragraphs).joinedload(DisciplineScopeParagraph.scope_paragraph),
        )
        .filter(DisciplineSection.id == section_id)
        .first()
    )
    if not section:
        return RedirectResponse("/proposals", status_code=302)

    # Sort scope paragraphs by phase order, then by order_index within phase
    from app.routers.scope_library import _phase_sort_key

    def _item_phase_key(item):
        phase = (item.scope_paragraph.title or "General") if item.scope_paragraph else "General"
        return (_phase_sort_key(phase)[0], item.order_index)

    scope_items = sorted(section.scope_paragraphs, key=_item_phase_key)

    # Also get available paragraphs not yet linked, sorted by phase
    linked_ids = [sp.scope_paragraph_id for sp in section.scope_paragraphs]

    available = (
        db.query(ScopeParagraph)
        .filter(ScopeParagraph.discipline == section.discipline)
        .all()
    )
    available.sort(key=lambda sp: _phase_sort_key(sp.title or "General"))

    # Group available paragraphs by phase for template
    available_by_phase: dict[str, list] = {}
    for sp in available:
        phase = sp.title or "General"
        available_by_phase.setdefault(phase, []).append(sp)

    # Parse fee_data from JSON string to dict for the template
    import json as _json
    fee_data = {}
    if section.fee_data:
        if isinstance(section.fee_data, str):
            try:
                fee_data = _json.loads(section.fee_data)
            except (ValueError, TypeError):
                fee_data = {}
        else:
            fee_data = section.fee_data

    return templates.TemplateResponse("disciplines/edit.html", {
        "request": request,
        "user_name": request.session.get("user_name"),
        "user_role": request.session.get("user_role"),
        "section": section,
        "fee_data": fee_data,
        "scope_items": scope_items,
        "available_paragraphs": available,
        "available_by_phase": available_by_phase,
        "linked_ids": linked_ids,
    })


# ---------- SAVE SCOPE ----------
@router.post("/disciplines/{section_id}/scope", response_class=HTMLResponse)
async def discipline_scope_save(request: Request, section_id: int, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        return RedirectResponse("/proposals", status_code=302)

    form = await request.form()

    # Get paragraph IDs from the form (order matters)
    paragraph_ids = form.getlist("paragraph_ids")

    # Clear existing and rebuild
    db.query(DisciplineScopeParagraph).filter(
        DisciplineScopeParagraph.discipline_section_id == section_id
    ).delete()
    db.flush()

    for idx, pid_str in enumerate(paragraph_ids):
        pid = int(pid_str)
        is_included = form.get(f"included_{pid}") == "on"
        override = form.get(f"override_{pid}", "").strip()
        db.add(DisciplineScopeParagraph(
            discipline_section_id=section_id,
            scope_paragraph_id=pid,
            order_index=idx,
            is_included=is_included,
            override_text=override if override else None,
        ))
    db.commit()

    return RedirectResponse(f"/disciplines/{section_id}/edit", status_code=302)


# ---------- SAVE FEE ----------
@router.post("/disciplines/{section_id}/fee", response_class=HTMLResponse)
async def discipline_fee_save(
    request: Request,
    section_id: int,
    fee_format: str = Form(...),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        return RedirectResponse("/proposals", status_code=302)

    form = await request.form()
    section.fee_format = fee_format

    if fee_format == "phase_breakdown":
        section.fee_data = {
            "total": float(form.get("fee_total", 0) or 0),
            "phases": {
                "sd": float(form.get("fee_sd", 0) or 0),
                "dd": float(form.get("fee_dd", 0) or 0),
                "cd": float(form.get("fee_cd", 0) or 0),
                "bn": float(form.get("fee_bn", 0) or 0),
                "ca": float(form.get("fee_ca", 0) or 0),
            }
        }
    elif fee_format == "total_only":
        section.fee_data = {"total": float(form.get("fee_total", 0) or 0)}
    elif fee_format == "lump_sum":
        section.fee_data = {
            "amount": float(form.get("fee_amount", 0) or 0),
            "narrative": form.get("fee_narrative", ""),
        }

    db.commit()
    return RedirectResponse(f"/disciplines/{section_id}/edit", status_code=302)


# ---------- SAVE EXCLUSIONS ----------
@router.post("/disciplines/{section_id}/exclusions", response_class=HTMLResponse)
async def discipline_exclusions_save(request: Request, section_id: int, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        return RedirectResponse("/proposals", status_code=302)

    form = await request.form()
    exclusions = [v.strip() for v in form.getlist("exclusions") if v.strip()]
    section.exclusions = exclusions
    db.commit()

    return RedirectResponse(f"/disciplines/{section_id}/edit", status_code=302)


# ---------- SUBMIT ----------
@router.post("/disciplines/{section_id}/submit", response_class=HTMLResponse)
async def discipline_submit(request: Request, section_id: int, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        return RedirectResponse("/proposals", status_code=302)

    section.status = "submitted"
    db.commit()

    _audit(db, section.proposal_id, request.session["user_id"], "section_submitted",
           {"discipline": section.discipline, "section_id": section_id})

    return RedirectResponse(f"/proposals/{section.proposal_id}?tab=disciplines", status_code=302)
