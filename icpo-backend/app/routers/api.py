"""
JSON API endpoints for the ICPO backend.
These complement the existing HTML-returning routes by providing
proper JSON responses for the Svelte frontend.
"""
import json
from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, Request, Depends, HTTPException, Body
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func as sa_func

from app.database import get_db
from app.models.user import User
from app.models.office import Office
from app.models.proposal import Proposal
from app.models.discipline import DisciplineSection, DisciplineScopeParagraph
from app.models.scope import ScopeParagraph
from app.models.icpo import ICPO
from app.models.notification import Notification
from app.models.audit import AuditLog
from app.models.client import Client
from app.models.proposal_scope import ProposalScopeLine
from app.services.auth import authenticate_user, hash_password
from app.services.notifications import create_notification, get_notifications_for_user, get_unread_count, mark_read

router = APIRouter(prefix="/api", tags=["api"])


# ===================== AUTH HELPERS =====================

def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_admin(request: Request, db: Session = Depends(get_db)) -> User:
    user = get_current_user(request, db)
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin required")
    return user


def _serialize_office(o):
    if not o:
        return None
    return {
        "id": o.id, "name": o.name, "code": o.code,
        "disciplines": o.disciplines or [],
        "contact_email": o.contact_email,
        "accounting_contact_email": o.accounting_contact_email,
        "marketing_contact_email": o.marketing_contact_email,
        "address": o.address, "biller_email": o.biller_email,
        "aka_name": o.aka_name,
    }


def _serialize_user(u):
    if not u:
        return None
    return {
        "id": u.id, "email": u.email, "name": u.name,
        "role": u.role, "office_id": u.office_id,
    }


def _parse_fee_data(raw):
    if raw is None:
        return {}
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return {}
    return raw


def _get_total_fee(section):
    fd = _parse_fee_data(section.fee_data)
    if section.fee_format == "phase_breakdown":
        phases = fd.get("phases", {})
        return sum(float(phases.get(k, 0)) for k in ("sd", "dd", "cd", "bn", "ca", "comm"))
    elif section.fee_format == "total_only":
        return float(fd.get("total", 0))
    elif section.fee_format == "lump_sum":
        return float(fd.get("amount", 0))
    return 0.0


def _serialize_discipline_section(s):
    return {
        "id": s.id,
        "proposal_id": s.proposal_id,
        "office_id": s.office_id,
        "office": _serialize_office(s.office) if s.office else None,
        "discipline": s.discipline,
        "fee_format": s.fee_format,
        "fee_data": _parse_fee_data(s.fee_data),
        "exclusions": s.exclusions or [],
        "status": s.status,
        "total_fee": _get_total_fee(s),
        "created_at": str(s.created_at) if s.created_at else None,
        "updated_at": str(s.updated_at) if s.updated_at else None,
    }


def _serialize_icpo(i):
    return {
        "id": i.id,
        "proposal_id": i.proposal_id,
        "sub_office_id": i.sub_office_id,
        "sub_office": _serialize_office(i.sub_office) if i.sub_office else None,
        "scope_summary": i.scope_summary,
        "fee_amount": float(i.fee_amount) if i.fee_amount else 0,
        "terms": i.terms,
        "status": i.status,
        "signed_at": str(i.signed_at) if i.signed_at else None,
        "signed_by": i.signed_by,
        "signer_title": i.signer_title,
        "signer_notes": i.signer_notes,
        "created_at": str(i.created_at) if i.created_at else None,
    }


def _serialize_proposal(p, include_sections=False, include_icpos=False):
    data = {
        "id": p.id, "title": p.title,
        "client_name": p.client_name,
        "project_name": p.project_name,
        "project_description": p.project_description,
        "lead_office_id": p.lead_office_id,
        "lead_contact_id": p.lead_contact_id,
        "lead_office": _serialize_office(p.lead_office) if p.lead_office else None,
        "lead_contact": _serialize_user(p.lead_contact) if p.lead_contact else None,
        "status": p.status,
        "created_at": str(p.created_at) if p.created_at else None,
        "updated_at": str(p.updated_at) if p.updated_at else None,
        "sent_at": str(p.sent_at) if p.sent_at else None,
        "awarded_at": str(p.awarded_at) if p.awarded_at else None,
    }
    if include_sections:
        data["discipline_sections"] = [_serialize_discipline_section(s) for s in (p.discipline_sections or [])]
    if include_icpos:
        data["icpos"] = [_serialize_icpo(i) for i in (p.icpos or [])]
    return data


def _audit(db, proposal_id, user_id, action, details=None):
    db.add(AuditLog(proposal_id=proposal_id, user_id=user_id, action=action, details=details))
    db.commit()


# ===================== AUTH =====================

@router.post("/auth/login")
async def api_login(request: Request, db: Session = Depends(get_db)):
    body = await request.json()
    email = body.get("email", "")
    password = body.get("password", "")
    user = authenticate_user(db, email, password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    request.session["user_id"] = user.id
    request.session["user_email"] = user.email
    request.session["user_name"] = user.name
    request.session["user_role"] = user.role
    return {"ok": True, "user": _serialize_user(user)}


@router.post("/auth/logout")
async def api_logout(request: Request):
    request.session.clear()
    return {"ok": True}


@router.get("/auth/me")
async def api_me(request: Request, db: Session = Depends(get_db)):
    try:
        user = get_current_user(request, db)
        return _serialize_user(user)
    except HTTPException:
        return JSONResponse(status_code=401, content={"detail": "Not authenticated"})


# ===================== DASHBOARD =====================

@router.get("/dashboard")
async def api_dashboard(request: Request, db: Session = Depends(get_db)):
    get_current_user(request, db)
    proposal_count = db.query(sa_func.count(Proposal.id)).scalar() or 0
    draft_count = db.query(sa_func.count(Proposal.id)).filter(Proposal.status == "draft").scalar() or 0
    awarded_count = db.query(sa_func.count(Proposal.id)).filter(Proposal.status == "awarded").scalar() or 0
    sent_count = db.query(sa_func.count(Proposal.id)).filter(Proposal.status == "sent_to_client").scalar() or 0
    pending_sections = db.query(sa_func.count(DisciplineSection.id)).filter(
        DisciplineSection.status.in_(["invited", "accepted"])
    ).scalar() or 0
    return {
        "proposal_count": proposal_count,
        "draft_count": draft_count,
        "awarded_count": awarded_count,
        "sent_count": sent_count,
        "pending_sections": pending_sections,
    }


# ===================== PROPOSALS =====================

@router.get("/proposals")
async def api_proposals(request: Request, status: Optional[str] = None, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    q = db.query(Proposal).options(joinedload(Proposal.lead_office), joinedload(Proposal.lead_contact))
    if status:
        q = q.filter(Proposal.status == status)
    elif user.role == "accounting":
        q = q.filter(Proposal.status == "awarded")
    proposals = q.order_by(Proposal.updated_at.desc()).all()
    return [_serialize_proposal(p) for p in proposals]


@router.post("/proposals")
async def api_create_proposal(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    body = await request.json()

    client_name = (body.get("client_name") or "").strip()
    if client_name:
        existing = db.query(Client).filter(Client.name == client_name).first()
        if not existing:
            db.add(Client(name=client_name))
            db.flush()

    proposal = Proposal(
        title=body.get("title", "Untitled"),
        client_name=client_name or None,
        project_name=body.get("project_name") or None,
        project_description=body.get("project_description") or None,
        lead_office_id=body.get("lead_office_id") or None,
        lead_contact_id=body.get("lead_contact_id") or None,
        status="draft",
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    _audit(db, proposal.id, user.id, "proposal_created", {"title": proposal.title})
    return _serialize_proposal(proposal)


@router.get("/proposals/{proposal_id}")
async def api_get_proposal(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    get_current_user(request, db)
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
        raise HTTPException(status_code=404, detail="Proposal not found")
    data = _serialize_proposal(proposal, include_sections=True, include_icpos=True)
    data["general_scope_lines"] = [
        {"id": l.id, "body_text": l.body_text, "order_index": l.order_index}
        for l in (proposal.general_scope_lines or [])
    ]
    return data


@router.put("/proposals/{proposal_id}")
async def api_update_proposal(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    body = await request.json()

    client_name = (body.get("client_name") or "").strip()
    if client_name:
        existing = db.query(Client).filter(Client.name == client_name).first()
        if not existing:
            db.add(Client(name=client_name))
            db.flush()

    proposal.title = body.get("title", proposal.title)
    proposal.client_name = client_name or None
    proposal.project_name = body.get("project_name") or None
    proposal.project_description = body.get("project_description") or None
    proposal.lead_office_id = body.get("lead_office_id") or None
    proposal.lead_contact_id = body.get("lead_contact_id") or None
    db.commit()
    _audit(db, proposal_id, user.id, "proposal_edited", {"title": proposal.title})
    db.refresh(proposal)
    return _serialize_proposal(proposal)


@router.post("/proposals/{proposal_id}/status")
async def api_change_status(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    body = await request.json()
    status = body.get("status", "")
    valid = {"draft", "sent_to_client", "awarded", "lost", "no_go"}
    if status not in valid:
        raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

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
        raise HTTPException(status_code=404, detail="Proposal not found")

    old_status = proposal.status
    proposal.status = status

    if status == "sent_to_client":
        proposal.sent_at = sa_func.now()
        db.commit()
        fee_sections = [s for s in proposal.discipline_sections if s.status == "submitted" and s.fee_data]
        total_fee = sum(_get_total_fee(s) for s in fee_sections)
        disciplines = [s.discipline for s in proposal.discipline_sections]
        create_notification(db, type="proposal_sent_to_client", recipient_role="marketing",
            payload={"project_name": proposal.project_name or proposal.title,
                     "client_name": proposal.client_name or "",
                     "disciplines": disciplines, "total_fee": total_fee,
                     "lead_office": proposal.lead_office.name if proposal.lead_office else "",
                     "date_sent": str(proposal.sent_at or "")},
            proposal_id=proposal.id)
    elif status == "awarded":
        proposal.awarded_at = sa_func.now()
        db.commit()
        fee_sections = [s for s in proposal.discipline_sections if s.status == "submitted" and s.fee_data]
        total_fee = sum(_get_total_fee(s) for s in fee_sections)
        payload = {"project_name": proposal.project_name or proposal.title,
                   "client_name": proposal.client_name or "", "total_fee": total_fee}
        create_notification(db, type="awarded", recipient_role="accounting", payload=payload, proposal_id=proposal.id)
    else:
        db.commit()

    _audit(db, proposal_id, user.id, "status_changed", {"from": old_status, "to": status})
    return {"ok": True, "status": status}


@router.delete("/proposals/{proposal_id}")
async def api_delete_proposal(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    _audit(db, proposal_id, user.id, "proposal_deleted", {"title": proposal.title})
    db.delete(proposal)
    db.commit()
    return {"ok": True}


# ===================== DISCIPLINES =====================

@router.post("/proposals/{proposal_id}/disciplines/invite")
async def api_discipline_invite(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    body = await request.json()
    office_id = body.get("office_id")
    discipline = body.get("discipline")
    if not discipline:
        raise HTTPException(status_code=400, detail="discipline required")

    section = DisciplineSection(
        proposal_id=proposal_id, office_id=office_id,
        discipline=discipline, status="invited",
    )
    db.add(section)
    db.commit()
    db.refresh(section)

    defaults = db.query(ScopeParagraph).filter(
        ScopeParagraph.discipline == discipline, ScopeParagraph.is_default == True
    ).order_by(ScopeParagraph.id).all()
    for idx, sp in enumerate(defaults):
        db.add(DisciplineScopeParagraph(
            discipline_section_id=section.id, scope_paragraph_id=sp.id,
            order_index=idx, is_included=True,
        ))
    db.commit()
    _audit(db, proposal_id, user.id, "discipline_invited", {"discipline": discipline})
    return _serialize_discipline_section(section)


@router.get("/disciplines/{section_id}")
async def api_get_discipline(request: Request, section_id: int, db: Session = Depends(get_db)):
    get_current_user(request, db)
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
        raise HTTPException(status_code=404, detail="Section not found")

    data = _serialize_discipline_section(section)
    data["scope_items"] = []
    for item in sorted(section.scope_paragraphs, key=lambda sp: sp.order_index):
        sp = item.scope_paragraph
        data["scope_items"].append({
            "id": item.id,
            "scope_paragraph_id": item.scope_paragraph_id,
            "order_index": item.order_index,
            "override_text": item.override_text,
            "is_included": item.is_included,
            "paragraph": {
                "id": sp.id, "discipline": sp.discipline,
                "title": sp.title, "body_text": sp.body_text,
                "is_default": sp.is_default,
            } if sp else None,
        })

    available = db.query(ScopeParagraph).filter(
        ScopeParagraph.discipline == section.discipline
    ).order_by(ScopeParagraph.title, ScopeParagraph.id).all()
    linked_ids = [item.scope_paragraph_id for item in section.scope_paragraphs]
    data["available_paragraphs"] = [{
        "id": sp.id, "discipline": sp.discipline, "title": sp.title,
        "body_text": sp.body_text, "is_default": sp.is_default, "tags": sp.tags or [],
        "linked": sp.id in linked_ids,
    } for sp in available]

    return data


@router.post("/disciplines/{section_id}/accept")
async def api_discipline_accept(request: Request, section_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404)
    section.status = "accepted"
    db.commit()
    _audit(db, section.proposal_id, user.id, "discipline_accepted", {"discipline": section.discipline})
    return {"ok": True}


@router.post("/disciplines/{section_id}/decline")
async def api_discipline_decline(request: Request, section_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404)
    section.status = "declined"
    db.commit()
    _audit(db, section.proposal_id, user.id, "discipline_declined", {"discipline": section.discipline})
    return {"ok": True}


@router.post("/disciplines/{section_id}/submit")
async def api_discipline_submit(request: Request, section_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404)
    section.status = "submitted"
    db.commit()
    _audit(db, section.proposal_id, user.id, "section_submitted", {"discipline": section.discipline})
    return {"ok": True}


@router.post("/disciplines/{section_id}/scope")
async def api_discipline_scope_save(request: Request, section_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404)
    body = await request.json()
    items = body.get("items", [])
    db.query(DisciplineScopeParagraph).filter(
        DisciplineScopeParagraph.discipline_section_id == section_id
    ).delete()
    db.flush()
    for idx, item in enumerate(items):
        db.add(DisciplineScopeParagraph(
            discipline_section_id=section_id,
            scope_paragraph_id=item["scope_paragraph_id"],
            order_index=idx,
            is_included=item.get("is_included", True),
            override_text=item.get("override_text") or None,
        ))
    db.commit()
    return {"ok": True}


@router.post("/disciplines/{section_id}/fee")
async def api_discipline_fee_save(request: Request, section_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404)
    body = await request.json()
    section.fee_format = body.get("fee_format", section.fee_format)
    section.fee_data = body.get("fee_data", section.fee_data)
    db.commit()
    return {"ok": True}


@router.post("/disciplines/{section_id}/exclusions")
async def api_discipline_exclusions_save(request: Request, section_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    section = db.query(DisciplineSection).filter(DisciplineSection.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404)
    body = await request.json()
    section.exclusions = body.get("exclusions", [])
    db.commit()
    return {"ok": True}


# ===================== ICPOs =====================

@router.post("/proposals/{proposal_id}/icpos/generate")
async def api_icpo_generate(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    proposal = (
        db.query(Proposal)
        .options(
            joinedload(Proposal.lead_office),
            joinedload(Proposal.discipline_sections).joinedload(DisciplineSection.office),
            joinedload(Proposal.discipline_sections).joinedload(DisciplineSection.scope_paragraphs).joinedload(DisciplineScopeParagraph.scope_paragraph),
        )
        .filter(Proposal.id == proposal_id)
        .first()
    )
    if not proposal or proposal.status != "awarded":
        raise HTTPException(status_code=400, detail="Proposal must be awarded")

    lead_office_id = proposal.lead_office_id
    generated = []
    for section in proposal.discipline_sections:
        if section.status != "submitted":
            continue
        if not section.office_id or section.office_id == lead_office_id:
            continue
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
            proposal_id=proposal.id, sub_office_id=section.office_id,
            scope_summary=scope_summary, fee_amount=fee_amount,
            terms="All services requested and provided, and all reimbursable expenses, shall comply with the terms and conditions of the Agreement between Client and Salas O\x27Brien.",
            status="pending",
        )
        db.add(icpo)
        db.flush()
        generated.append(icpo)
        office = section.office
        create_notification(db, type="icpo_issued", recipient_email=office.contact_email if office else None,
            payload={"project_name": proposal.project_name or proposal.title,
                     "discipline": section.discipline, "fee_amount": float(fee_amount), "icpo_id": icpo.id},
            proposal_id=proposal.id)
    db.commit()
    _audit(db, proposal_id, user.id, "icpos_generated")
    return [_serialize_icpo(i) for i in generated]


@router.get("/proposals/{proposal_id}/icpos")
async def api_icpo_list(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    get_current_user(request, db)
    icpos = db.query(ICPO).options(joinedload(ICPO.sub_office)).filter(
        ICPO.proposal_id == proposal_id
    ).order_by(ICPO.id).all()
    return [_serialize_icpo(i) for i in icpos]


@router.get("/icpo/{icpo_id}")
async def api_get_icpo(request: Request, icpo_id: int, db: Session = Depends(get_db)):
    get_current_user(request, db)
    icpo = db.query(ICPO).options(
        joinedload(ICPO.sub_office),
        joinedload(ICPO.proposal).joinedload(Proposal.lead_office),
    ).filter(ICPO.id == icpo_id).first()
    if not icpo:
        raise HTTPException(status_code=404)
    data = _serialize_icpo(icpo)
    data["proposal"] = _serialize_proposal(icpo.proposal)
    return data


@router.post("/icpo/{icpo_id}/sign")
async def api_icpo_sign(request: Request, icpo_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    body = await request.json()
    icpo = db.query(ICPO).options(
        joinedload(ICPO.proposal).joinedload(Proposal.lead_office),
        joinedload(ICPO.sub_office),
    ).filter(ICPO.id == icpo_id).first()
    if not icpo:
        raise HTTPException(status_code=404)
    icpo.status = "signed"
    icpo.signed_by = body.get("signed_by", "")
    icpo.signer_title = body.get("signer_title", "")
    icpo.signed_at = datetime.utcnow()
    db.commit()
    create_notification(db, type="icpo_signed", recipient_role="accounting",
        payload={"project_name": icpo.proposal.project_name or icpo.proposal.title,
                 "sub_office": icpo.sub_office.name if icpo.sub_office else "",
                 "fee_amount": float(icpo.fee_amount) if icpo.fee_amount else 0,
                 "signed_by": icpo.signed_by, "signed_at": str(icpo.signed_at)},
        proposal_id=icpo.proposal_id)
    _audit(db, icpo.proposal_id, user.id, "icpo_signed", {"icpo_id": icpo.id, "signed_by": icpo.signed_by})
    return {"ok": True}


@router.post("/icpo/{icpo_id}/reject")
async def api_icpo_reject(request: Request, icpo_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    body = await request.json()
    icpo = db.query(ICPO).filter(ICPO.id == icpo_id).first()
    if not icpo:
        raise HTTPException(status_code=404)
    icpo.status = "rejected"
    icpo.signer_notes = body.get("signer_notes") or None
    db.commit()
    _audit(db, icpo.proposal_id, user.id, "icpo_rejected", {"icpo_id": icpo.id})
    return {"ok": True}


# ===================== NOTIFICATIONS =====================

@router.get("/notifications")
async def api_notifications(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    notifications = get_notifications_for_user(db, user.role, user.email)
    return [{
        "id": n.id, "type": n.type,
        "recipient_role": n.recipient_role,
        "payload": n.payload,
        "delivery_status": n.delivery_status,
        "sent_at": str(n.sent_at) if n.sent_at else None,
        "related_proposal_id": n.related_proposal_id,
    } for n in notifications]


@router.get("/notifications/count")
async def api_notification_count(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    count = get_unread_count(db, user.role, user.email)
    return {"count": count}


@router.post("/notifications/{notification_id}/read")
async def api_notification_mark_read(request: Request, notification_id: int, db: Session = Depends(get_db)):
    get_current_user(request, db)
    mark_read(db, notification_id)
    return {"ok": True}


# ===================== AUDIT LOGS =====================

@router.get("/proposals/{proposal_id}/audit")
async def api_audit_logs(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    get_current_user(request, db)
    logs = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.user))
        .filter(AuditLog.proposal_id == proposal_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    return [{
        "id": l.id, "action": l.action, "details": l.details,
        "created_at": str(l.created_at) if l.created_at else None,
        "user": _serialize_user(l.user) if l.user else None,
    } for l in logs]


# ===================== ADMIN: OFFICES =====================

@router.get("/offices")
async def api_offices(request: Request, db: Session = Depends(get_db)):
    get_current_user(request, db)
    offices = db.query(Office).order_by(Office.name).all()
    return [_serialize_office(o) for o in offices]


@router.post("/offices")
async def api_create_office(request: Request, db: Session = Depends(get_db)):
    require_admin(request, db)
    body = await request.json()
    office = Office(
        name=body.get("name", ""),
        contact_email=body.get("contact_email") or None,
        accounting_contact_email=body.get("accounting_contact_email") or None,
        marketing_contact_email=body.get("marketing_contact_email") or None,
    )
    db.add(office)
    db.commit()
    db.refresh(office)
    return _serialize_office(office)


@router.put("/offices/{office_id}")
async def api_update_office(request: Request, office_id: int, db: Session = Depends(get_db)):
    require_admin(request, db)
    office = db.query(Office).filter(Office.id == office_id).first()
    if not office:
        raise HTTPException(status_code=404)
    body = await request.json()
    office.name = body.get("name", office.name)
    office.contact_email = body.get("contact_email") or None
    office.accounting_contact_email = body.get("accounting_contact_email") or None
    office.marketing_contact_email = body.get("marketing_contact_email") or None
    db.commit()
    return _serialize_office(office)


@router.delete("/offices/{office_id}")
async def api_delete_office(request: Request, office_id: int, db: Session = Depends(get_db)):
    require_admin(request, db)
    office = db.query(Office).filter(Office.id == office_id).first()
    if not office:
        raise HTTPException(status_code=404)
    db.delete(office)
    db.commit()
    return {"ok": True}


# ===================== ADMIN: CLIENTS =====================

@router.get("/clients")
async def api_clients(request: Request, db: Session = Depends(get_db)):
    get_current_user(request, db)
    clients = db.query(Client).order_by(Client.name).all()
    return [{"id": c.id, "name": c.name} for c in clients]


@router.post("/clients")
async def api_create_client(request: Request, db: Session = Depends(get_db)):
    require_admin(request, db)
    body = await request.json()
    client = Client(name=body.get("name", ""))
    db.add(client)
    db.commit()
    db.refresh(client)
    return {"id": client.id, "name": client.name}


@router.delete("/clients/{client_id}")
async def api_delete_client(request: Request, client_id: int, db: Session = Depends(get_db)):
    require_admin(request, db)
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404)
    db.delete(client)
    db.commit()
    return {"ok": True}


# ===================== ADMIN: SCOPE LIBRARY =====================

@router.get("/scope-library")
async def api_scope_library(request: Request, discipline: Optional[str] = None, db: Session = Depends(get_db)):
    get_current_user(request, db)
    q = db.query(ScopeParagraph).order_by(ScopeParagraph.discipline, ScopeParagraph.title)
    if discipline:
        q = q.filter(ScopeParagraph.discipline == discipline)
    paragraphs = q.all()
    return [{
        "id": p.id, "discipline": p.discipline, "title": p.title,
        "body_text": p.body_text, "is_default": p.is_default,
        "tags": p.tags or [],
    } for p in paragraphs]


@router.post("/scope-library")
async def api_create_scope(request: Request, db: Session = Depends(get_db)):
    require_admin(request, db)
    body = await request.json()
    sp = ScopeParagraph(
        discipline=body.get("discipline", ""),
        title=body.get("title", ""),
        body_text=body.get("body_text", ""),
        is_default=body.get("is_default", False),
        tags=body.get("tags", []),
    )
    db.add(sp)
    db.commit()
    db.refresh(sp)
    return {"id": sp.id, "discipline": sp.discipline, "title": sp.title, "body_text": sp.body_text,
            "is_default": sp.is_default, "tags": sp.tags or []}


@router.put("/scope-library/{paragraph_id}")
async def api_update_scope(request: Request, paragraph_id: int, db: Session = Depends(get_db)):
    require_admin(request, db)
    p = db.query(ScopeParagraph).filter(ScopeParagraph.id == paragraph_id).first()
    if not p:
        raise HTTPException(status_code=404)
    body = await request.json()
    p.title = body.get("title", p.title)
    p.body_text = body.get("body_text", p.body_text)
    p.discipline = body.get("discipline", p.discipline)
    p.is_default = body.get("is_default", p.is_default)
    p.tags = body.get("tags", p.tags)
    db.commit()
    return {"id": p.id, "discipline": p.discipline, "title": p.title, "body_text": p.body_text,
            "is_default": p.is_default, "tags": p.tags or []}


@router.delete("/scope-library/{paragraph_id}")
async def api_delete_scope(request: Request, paragraph_id: int, db: Session = Depends(get_db)):
    require_admin(request, db)
    p = db.query(ScopeParagraph).filter(ScopeParagraph.id == paragraph_id).first()
    if not p:
        raise HTTPException(status_code=404)
    db.delete(p)
    db.commit()
    return {"ok": True}


# ===================== USERS =====================

@router.get("/users")
async def api_users(request: Request, db: Session = Depends(get_db)):
    get_current_user(request, db)
    users = db.query(User).order_by(User.name).all()
    return [_serialize_user(u) for u in users]


# ===================== EXPORT =====================

@router.get("/proposals/{proposal_id}/export/docx")
async def api_export_docx(request: Request, proposal_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    from app.services.docx_export import generate_proposal_docx
    from fastapi.responses import Response
    import unicodedata, re, urllib.parse
    try:
        docx_bytes = generate_proposal_docx(db, proposal_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Export failed")
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    raw_name = proposal.project_name or proposal.title or "Proposal"
    ascii_name = unicodedata.normalize("NFKD", raw_name).encode("ascii", "ignore").decode()
    ascii_name = re.sub(r"[^\w\s\-.]", "", ascii_name).strip() or "Proposal"
    filename = f"{ascii_name} - Proposal.docx"
    utf8_filename = urllib.parse.quote(f"{raw_name} - Proposal.docx")
    _audit(db, proposal_id, user.id, "docx_exported")
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\"; filename*=UTF-8\x27\x27{utf8_filename}"},
    )
