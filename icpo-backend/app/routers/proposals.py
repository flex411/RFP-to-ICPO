from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func as sa_func

from app.database import get_db
from app.models.proposal import Proposal
from app.models.office import Office
from app.models.user import User
from app.models.discipline import DisciplineSection
from app.models.audit import AuditLog
from app.models.icpo import ICPO
from app.models.client import Client
from app.models.proposal_scope import ProposalScopeLine
from app.services.notifications import create_notification

router = APIRouter(prefix="/proposals", tags=["proposals"])
templates = Jinja2Templates(directory="app/templates")

import json as _json

def _tpl_parse_json(val, default=None):
    if val is None:
        return default if default is not None else {}
    if isinstance(val, str):
        try:
            return _json.loads(val)
        except (ValueError, TypeError):
            return default if default is not None else {}
    return val

templates.env.filters["parse_json"] = _tpl_parse_json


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


def _parse_fee_data(raw) -> dict:
    if raw is None:
        return {}
    if isinstance(raw, str):
        import json
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return {}
    return raw

def _get_total_fee(section: DisciplineSection) -> float:
    fd = _parse_fee_data(section.fee_data)
    if section.fee_format == "phase_breakdown":
        phases = fd.get("phases", {})
        return sum(float(phases.get(k, 0)) for k in ("sd", "dd", "cd", "bn", "ca", "comm"))
    elif section.fee_format == "total_only":
        return float(fd.get("total", 0))
    elif section.fee_format == "lump_sum":
        return float(fd.get("amount", 0))
    return 0.0


# ---------- LIST ----------
@router.get("", response_class=HTMLResponse)
async def proposal_list(request: Request, status: str | None = None, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    q = db.query(Proposal).options(joinedload(Proposal.lead_office), joinedload(Proposal.lead_contact))
    user_role = request.session.get("user_role")
    if status:
        q = q.filter(Proposal.status == status)
    elif user_role == "accounting":
        status = "awarded"
        q = q.filter(Proposal.status == "awarded")
    proposals = q.order_by(Proposal.updated_at.desc()).all()

    ctx = _base_ctx(request)
    ctx["proposals"] = proposals
    ctx["current_status"] = status
    return templates.TemplateResponse("proposals/list.html", ctx)


# ---------- NEW FORM ----------
@router.get("/new", response_class=HTMLResponse)
async def proposal_new(request: Request, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    ctx = _base_ctx(request)
    ctx["offices"] = db.query(Office).order_by(Office.name).all()
    ctx["users"] = db.query(User).order_by(User.name).all()
    ctx["clients"] = db.query(Client).order_by(Client.name).all()
    return templates.TemplateResponse("proposals/new.html", ctx)


# ---------- CREATE ----------
@router.post("", response_class=HTMLResponse)
async def proposal_create(
    request: Request,
    title: str = Form(...),
    client_name: str = Form(""),
    project_name: str = Form(""),
    project_description: str = Form(""),
    lead_office_id: int = Form(None),
    lead_contact_id: int = Form(None),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    # Auto-create client if new
    if client_name and client_name.strip():
        from app.models.client import Client
        existing = db.query(Client).filter(Client.name == client_name.strip()).first()
        if not existing:
            db.add(Client(name=client_name.strip()))
            db.flush()

    proposal = Proposal(
        title=title,
        client_name=client_name.strip() if client_name else None,
        project_name=project_name or None,
        project_description=project_description or None,
        lead_office_id=lead_office_id if lead_office_id else None,
        lead_contact_id=lead_contact_id if lead_contact_id else None,
        status="draft",
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)

    _audit(db, proposal.id, request.session["user_id"], "proposal_created", {"title": title})
    return RedirectResponse(f"/proposals/{proposal.id}", status_code=302)


# ---------- DETAIL ----------
@router.get("/{proposal_id}", response_class=HTMLResponse)
async def proposal_detail(
    request: Request, proposal_id: int, tab: str = "overview", db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    proposal = (
        db.query(Proposal)
        .options(
            joinedload(Proposal.lead_office),
            joinedload(Proposal.lead_contact),
            joinedload(Proposal.discipline_sections).joinedload(DisciplineSection.office),
            joinedload(Proposal.icpos).joinedload(ICPO.sub_office),
            joinedload(Proposal.general_scope_lines),
        )
        .filter(Proposal.id == proposal_id)
        .first()
    )
    if not proposal:
        return RedirectResponse("/proposals", status_code=302)

    # Audit logs for audit tab
    audit_logs = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.user))
        .filter(AuditLog.proposal_id == proposal_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )

    # Fee summary for fees tab
    fee_sections = [s for s in proposal.discipline_sections if s.status == "submitted" and s.fee_data]

    # All exclusions for exclusions tab
    exclusion_sections = [
        s for s in proposal.discipline_sections if s.exclusions
    ]

    offices = db.query(Office).order_by(Office.name).all()

    ctx = _base_ctx(request)
    ctx["proposal"] = proposal
    ctx["tab"] = tab
    ctx["audit_logs"] = audit_logs
    ctx["fee_sections"] = fee_sections
    ctx["exclusion_sections"] = exclusion_sections
    ctx["offices"] = offices
    ctx["disciplines_list"] = ["Mechanical", "Electrical", "Plumbing", "Telecom", "Security", "Audiovisual", "Structural", "Civil", "Acoustics", "Geothermal", "Commissioning", "Building Envelope", "Energy Modeling"]
    ctx["clients"] = db.query(Client).order_by(Client.name).all()
    return templates.TemplateResponse("proposals/detail.html", ctx)


# ---------- EDIT ----------
@router.post("/{proposal_id}/edit", response_class=HTMLResponse)
async def proposal_edit(
    request: Request,
    proposal_id: int,
    title: str = Form(...),
    client_name: str = Form(""),
    project_name: str = Form(""),
    project_description: str = Form(""),
    lead_office_id: int = Form(None),
    lead_contact_id: int = Form(None),
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        return RedirectResponse("/proposals", status_code=302)

    # Auto-create client if new
    if client_name and client_name.strip():
        from app.models.client import Client
        existing = db.query(Client).filter(Client.name == client_name.strip()).first()
        if not existing:
            db.add(Client(name=client_name.strip()))
            db.flush()

    proposal.title = title
    proposal.client_name = client_name.strip() if client_name else None
    proposal.project_name = project_name or None
    proposal.project_description = project_description or None
    proposal.lead_office_id = lead_office_id if lead_office_id else None
    proposal.lead_contact_id = lead_contact_id if lead_contact_id else None
    db.commit()

    _audit(db, proposal_id, request.session["user_id"], "proposal_edited", {"title": title})
    return RedirectResponse(f"/proposals/{proposal_id}", status_code=302)


# ---------- STATUS CHANGE (Step 10) ----------
@router.post("/{proposal_id}/status", response_class=HTMLResponse)
async def proposal_status(
    request: Request,
    proposal_id: int,
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    form = await request.form()
    status = form.get("status", "")

    valid = {"draft", "sent_to_client", "awarded", "lost", "no_go"}
    if status not in valid:
        return RedirectResponse(f"/proposals/{proposal_id}", status_code=302)

    proposal = (
        db.query(Proposal)
        .options(
            joinedload(Proposal.lead_office),
            joinedload(Proposal.discipline_sections).joinedload(DisciplineSection.office),
        )
        .filter(Proposal.id == proposal_id)
        .first()
    )
    if not proposal:
        return RedirectResponse("/proposals", status_code=302)

    old_status = proposal.status
    proposal.status = status

    # --- Sent to Client flow ---
    if status == "sent_to_client":
        proposal.sent_at = sa_func.now()
        db.commit()

        fee_sections = [s for s in proposal.discipline_sections if s.status == "submitted" and s.fee_data]
        total_fee = sum(_get_total_fee(s) for s in fee_sections)
        disciplines = [s.discipline for s in proposal.discipline_sections]

        create_notification(
            db,
            type="proposal_sent_to_client",
            recipient_role="marketing",
            payload={
                "project_name": proposal.project_name or proposal.title,
                "client_name": proposal.client_name or "",
                "disciplines": disciplines,
                "total_fee": total_fee,
                "lead_office": proposal.lead_office.name if proposal.lead_office else "",
                "date_sent": str(proposal.sent_at or ""),
            },
            proposal_id=proposal.id,
        )

    # --- Awarded flow ---
    elif status == "awarded":
        proposal.awarded_at = sa_func.now()
        db.commit()

        fee_sections = [s for s in proposal.discipline_sections if s.status == "submitted" and s.fee_data]
        total_fee = sum(_get_total_fee(s) for s in fee_sections)

        contracted_fee = form.get("contracted_fee", "")
        award_date = form.get("award_date", "")
        award_notes = form.get("award_notes", "")

        payload = {
            "project_name": proposal.project_name or proposal.title,
            "client_name": proposal.client_name or "",
            "total_fee": total_fee,
            "contracted_fee": contracted_fee,
            "award_date": award_date,
            "notes": award_notes,
        }

        # Notify accounting
        create_notification(
            db,
            type="awarded",
            recipient_role="accounting",
            payload=payload,
            proposal_id=proposal.id,
        )

        # Notify each sub-office
        lead_office_id = proposal.lead_office_id
        notified_offices = set()
        for section in proposal.discipline_sections:
            if section.office_id and section.office_id != lead_office_id and section.office_id not in notified_offices:
                notified_offices.add(section.office_id)
                office = section.office
                create_notification(
                    db,
                    type="awarded",
                    recipient_email=office.contact_email if office else None,
                    payload={
                        **payload,
                        "message": f"The project '{proposal.project_name or proposal.title}' has been awarded.",
                    },
                    proposal_id=proposal.id,
                )
    else:
        db.commit()

    _audit(db, proposal_id, request.session["user_id"], "status_changed",
           {"from": old_status, "to": status})
    return RedirectResponse(f"/proposals/{proposal_id}", status_code=302)


# ---------- DOCX EXPORT (Step 7) ----------
@router.get("/{proposal_id}/export/docx")
async def proposal_export_docx(
    request: Request, proposal_id: int, db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    from app.services.docx_export import generate_proposal_docx

    try:
        docx_bytes = generate_proposal_docx(db, proposal_id)
    except ValueError:
        return RedirectResponse(f"/proposals/{proposal_id}?tab=export", status_code=302)

    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    import unicodedata, re, urllib.parse
    raw_name = proposal.project_name or proposal.title or "Proposal"
    # ASCII-safe filename
    ascii_name = unicodedata.normalize("NFKD", raw_name).encode("ascii", "ignore").decode()
    ascii_name = re.sub(r'[^\w\s\-.]', '', ascii_name).strip() or "Proposal"
    filename = f"{ascii_name} - Proposal.docx"
    # UTF-8 filename* for browsers that support it
    utf8_filename = urllib.parse.quote(f"{raw_name} - Proposal.docx")

    _audit(db, proposal_id, request.session["user_id"], "docx_exported")

    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\"; filename*=UTF-8''{utf8_filename}"},
    )


# ---------- MARKETING VIEW (Step 10) ----------
@router.get("/{proposal_id}/marketing", response_class=HTMLResponse)
async def proposal_marketing_view(
    request: Request, proposal_id: int, db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    user_role = request.session.get("user_role")
    if user_role not in ("marketing", "admin"):
        return RedirectResponse("/proposals", status_code=302)

    proposal = (
        db.query(Proposal)
        .options(
            joinedload(Proposal.lead_office),
            joinedload(Proposal.lead_contact),
            joinedload(Proposal.discipline_sections).joinedload(DisciplineSection.office),
        )
        .filter(Proposal.id == proposal_id)
        .first()
    )
    if not proposal:
        return RedirectResponse("/proposals", status_code=302)

    fee_sections = [s for s in proposal.discipline_sections if s.status == "submitted" and s.fee_data]
    total_fee = sum(_get_total_fee(s) for s in fee_sections)

    ctx = _base_ctx(request)
    ctx["proposal"] = proposal
    ctx["total_fee"] = total_fee
    return templates.TemplateResponse("proposals/marketing_view.html", ctx)


# ---------- ACCOUNTING VIEW (Step 13) ----------
@router.get("/{proposal_id}/accounting", response_class=HTMLResponse)
async def proposal_accounting_view(
    request: Request, proposal_id: int, db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    user_role = request.session.get("user_role")
    if user_role not in ("accounting", "admin"):
        return RedirectResponse("/proposals", status_code=302)

    proposal = (
        db.query(Proposal)
        .options(
            joinedload(Proposal.lead_office),
            joinedload(Proposal.lead_contact),
            joinedload(Proposal.discipline_sections).joinedload(DisciplineSection.office),
            joinedload(Proposal.icpos).joinedload(ICPO.sub_office),
        )
        .filter(Proposal.id == proposal_id)
        .first()
    )
    if not proposal:
        return RedirectResponse("/proposals", status_code=302)

    fee_sections = [s for s in proposal.discipline_sections if s.status == "submitted" and s.fee_data]
    total_fee = sum(_get_total_fee(s) for s in fee_sections)

    ctx = _base_ctx(request)
    ctx["proposal"] = proposal
    ctx["total_fee"] = total_fee
    ctx["fee_sections"] = fee_sections
    return templates.TemplateResponse("proposals/accounting_view.html", ctx)


# ---------- DELETE ----------
@router.post("/{proposal_id}/delete", response_class=HTMLResponse)
async def proposal_delete(
    request: Request,
    proposal_id: int,
    db: Session = Depends(get_db),
):
    redirect = require_login(request)
    if redirect:
        return redirect

    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if proposal:
        _audit(db, proposal_id, request.session["user_id"], "proposal_deleted", {"title": proposal.title})
        db.delete(proposal)
        db.commit()

    return RedirectResponse("/proposals", status_code=302)


# ---------- GENERAL SCOPE SAVE ----------
@router.post("/{proposal_id}/general-scope", response_class=HTMLResponse)
async def proposal_general_scope_save(
    request: Request, proposal_id: int, db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        return RedirectResponse("/proposals", status_code=302)

    form = await request.form()
    lines = form.getlist("scope_lines")

    # Clear existing and rebuild
    db.query(ProposalScopeLine).filter(
        ProposalScopeLine.proposal_id == proposal_id
    ).delete()
    db.flush()

    for idx, text in enumerate(lines):
        text = text.strip()
        if text:
            db.add(ProposalScopeLine(
                proposal_id=proposal_id,
                body_text=text,
                order_index=idx,
            ))
    db.commit()

    _audit(db, proposal_id, request.session["user_id"], "general_scope_saved")
    return RedirectResponse(f"/proposals/{proposal_id}?tab=general_scope", status_code=302)


# ---------- CLIENT SEARCH API (typeahead) ----------
from fastapi.responses import JSONResponse

@router.get("/api/clients/search", response_class=JSONResponse)
async def client_search(request: Request, q: str = "", db: Session = Depends(get_db)):
    if not request.session.get("user_id"):
        return JSONResponse([])
    from app.models.client import Client
    query = db.query(Client.name)
    if q:
        query = query.filter(Client.name.ilike(f"%{q}%"))
    results = query.order_by(Client.name).limit(15).all()
    return JSONResponse([r[0] for r in results])
