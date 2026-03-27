from datetime import datetime

from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.proposal import Proposal
from app.models.discipline import DisciplineSection, DisciplineScopeParagraph
from app.models.icpo import ICPO
from app.models.audit import AuditLog
from app.services.notifications import create_notification

router = APIRouter(tags=["icpo"])
templates = Jinja2Templates(directory="app/templates")

STANDARD_TERMS = (
    "All services requested and provided, and all reimbursable expenses, "
    "shall comply with the terms and conditions of the Agreement between "
    "Client and Salas O'Brien."
)


def require_login(request: Request):
    if not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=302)
    return None


def _base_ctx(request: Request):
    return {
        "request": request,
        "user_name": request.session.get("user_name"),
        "user_role": request.session.get("user_role"),
    }


def _audit(db: Session, proposal_id: int, user_id: int, action: str, details: dict | None = None):
    db.add(AuditLog(proposal_id=proposal_id, user_id=user_id, action=action, details=details))
    db.commit()


def _get_total_fee(section: DisciplineSection) -> float:
    fd = section.fee_data or {}
    if section.fee_format == "phase_breakdown":
        phases = fd.get("phases", {})
        return sum(float(phases.get(k, 0)) for k in ("sd", "dd", "cd", "ca", "comm"))
    elif section.fee_format == "total_only":
        return float(fd.get("total", 0))
    elif section.fee_format == "lump_sum":
        return float(fd.get("amount", 0))
    return 0.0


# ---------- GENERATE ICPOs ----------
@router.post("/proposals/{proposal_id}/icpos/generate", response_class=HTMLResponse)
async def icpo_generate(
    request: Request, proposal_id: int, db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    proposal = (
        db.query(Proposal)
        .options(
            joinedload(Proposal.lead_office),
            joinedload(Proposal.discipline_sections)
            .joinedload(DisciplineSection.office),
            joinedload(Proposal.discipline_sections)
            .joinedload(DisciplineSection.scope_paragraphs)
            .joinedload(DisciplineScopeParagraph.scope_paragraph),
        )
        .filter(Proposal.id == proposal_id)
        .first()
    )
    if not proposal or proposal.status != "awarded":
        return RedirectResponse(f"/proposals/{proposal_id}", status_code=302)

    lead_office_id = proposal.lead_office_id

    for section in proposal.discipline_sections:
        if section.status != "submitted":
            continue
        if not section.office_id or section.office_id == lead_office_id:
            continue

        # Build scope summary from included paragraphs
        scope_items = sorted(section.scope_paragraphs, key=lambda sp: sp.order_index)
        scope_lines = []
        for item in scope_items:
            if not item.is_included:
                continue
            text = item.override_text or (item.scope_paragraph.body_text if item.scope_paragraph else "")
            if text:
                scope_lines.append(text.strip())
        scope_summary = "\n\n".join(scope_lines)

        fee_amount = _get_total_fee(section)

        icpo = ICPO(
            proposal_id=proposal.id,
            sub_office_id=section.office_id,
            scope_summary=scope_summary,
            fee_amount=fee_amount,
            terms=STANDARD_TERMS,
            status="pending",
        )
        db.add(icpo)
        db.flush()

        # Notify sub-office
        office = section.office
        create_notification(
            db,
            type="icpo_issued",
            recipient_email=office.contact_email if office else None,
            payload={
                "project_name": proposal.project_name or proposal.title,
                "discipline": section.discipline,
                "fee_amount": float(fee_amount),
                "icpo_id": icpo.id,
            },
            proposal_id=proposal.id,
        )

    db.commit()

    _audit(db, proposal_id, request.session["user_id"], "icpos_generated")
    return RedirectResponse(f"/proposals/{proposal_id}/icpos", status_code=302)


# ---------- LIST ICPOs for a proposal ----------
@router.get("/proposals/{proposal_id}/icpos", response_class=HTMLResponse)
async def icpo_list(
    request: Request, proposal_id: int, db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    proposal = (
        db.query(Proposal)
        .options(joinedload(Proposal.lead_office))
        .filter(Proposal.id == proposal_id)
        .first()
    )
    if not proposal:
        return RedirectResponse("/proposals", status_code=302)

    icpos = (
        db.query(ICPO)
        .options(joinedload(ICPO.sub_office))
        .filter(ICPO.proposal_id == proposal_id)
        .order_by(ICPO.id)
        .all()
    )

    ctx = _base_ctx(request)
    ctx["proposal"] = proposal
    ctx["icpos"] = icpos
    return templates.TemplateResponse("icpo/list.html", ctx)


# ---------- REVIEW ----------
@router.get("/icpo/{icpo_id}/review", response_class=HTMLResponse)
async def icpo_review(
    request: Request, icpo_id: int, db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    icpo = (
        db.query(ICPO)
        .options(
            joinedload(ICPO.sub_office),
            joinedload(ICPO.proposal).joinedload(Proposal.lead_office),
        )
        .filter(ICPO.id == icpo_id)
        .first()
    )
    if not icpo:
        return RedirectResponse("/proposals", status_code=302)

    ctx = _base_ctx(request)
    ctx["icpo"] = icpo
    return templates.TemplateResponse("icpo/review.html", ctx)


# ---------- SIGN ----------
@router.post("/icpo/{icpo_id}/sign", response_class=HTMLResponse)
async def icpo_sign(
    request: Request,
    icpo_id: int,
    signed_by: str = Form(...),
    signer_title: str = Form(...),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    icpo = (
        db.query(ICPO)
        .options(
            joinedload(ICPO.proposal).joinedload(Proposal.lead_office),
            joinedload(ICPO.sub_office),
        )
        .filter(ICPO.id == icpo_id)
        .first()
    )
    if not icpo:
        return RedirectResponse("/proposals", status_code=302)

    icpo.status = "signed"
    icpo.signed_by = signed_by
    icpo.signer_title = signer_title
    icpo.signed_at = datetime.utcnow()
    db.commit()

    # Notify accounting
    create_notification(
        db,
        type="icpo_signed",
        recipient_role="accounting",
        payload={
            "project_name": icpo.proposal.project_name or icpo.proposal.title,
            "sub_office": icpo.sub_office.name if icpo.sub_office else "",
            "fee_amount": float(icpo.fee_amount) if icpo.fee_amount else 0,
            "signed_by": signed_by,
            "signed_at": str(icpo.signed_at),
        },
        proposal_id=icpo.proposal_id,
    )

    _audit(db, icpo.proposal_id, request.session["user_id"], "icpo_signed",
           {"icpo_id": icpo.id, "signed_by": signed_by})

    return RedirectResponse(f"/icpo/{icpo_id}/review", status_code=302)


# ---------- REJECT ----------
@router.post("/icpo/{icpo_id}/reject", response_class=HTMLResponse)
async def icpo_reject(
    request: Request,
    icpo_id: int,
    signer_notes: str = Form(""),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    icpo = db.query(ICPO).filter(ICPO.id == icpo_id).first()
    if not icpo:
        return RedirectResponse("/proposals", status_code=302)

    icpo.status = "rejected"
    icpo.signer_notes = signer_notes or None
    db.commit()

    _audit(db, icpo.proposal_id, request.session["user_id"], "icpo_rejected",
           {"icpo_id": icpo.id, "notes": signer_notes})

    return RedirectResponse(f"/icpo/{icpo_id}/review", status_code=302)
