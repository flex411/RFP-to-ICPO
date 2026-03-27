import json
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.scope import ScopeParagraph
from app.models.discipline import DisciplineScopeParagraph

router = APIRouter(prefix="/admin/scope-library", tags=["scope-library"])
templates = Jinja2Templates(directory="app/templates")

DISCIPLINES = ['Mechanical', 'Electrical', 'Plumbing', 'Telecom', 'Security', 'Audiovisual', 'Structural', 'Civil', 'Acoustics', 'Geothermal', 'Commissioning', 'Building Envelope', 'Energy Modeling']

# Canonical phase ordering
PHASE_ORDER = [
    "Service Summary",
    "Schematic Design",
    "Design Development",
    "Construction Documents",
    "Bid & Negotiation",
    "Construction Administration",
    "Exclusions",
]

# Map various names/abbreviations to canonical phase names
_PHASE_ALIASES = {
    "service summary": "Service Summary",
    "sd": "Schematic Design", "schematic design": "Schematic Design",
    "dd": "Design Development", "design development": "Design Development",
    "design": "Design Development",  # legacy catch-all
    "cd": "Construction Documents", "construction documents": "Construction Documents",
    "b&n": "Bid & Negotiation", "bid & negotiation": "Bid & Negotiation",
    "bid/permit": "Bid & Negotiation", "bid": "Bid & Negotiation",
    "ca": "Construction Administration", "construction administration": "Construction Administration",
    "exclusions": "Exclusions",
}

def normalize_phase(phase_name: str) -> str:
    """Normalize a phase name to its canonical form."""
    name = phase_name.strip().lower()
    if name in _PHASE_ALIASES:
        return _PHASE_ALIASES[name]
    # Partial match
    for alias, canonical in _PHASE_ALIASES.items():
        if name.startswith(alias[:4]):
            return canonical
    return phase_name.strip()  # return as-is if no match

def _phase_sort_key(phase_name: str) -> tuple:
    """Sort phases in canonical order. Unknown phases go before Exclusions."""
    canonical = normalize_phase(phase_name)
    for i, p in enumerate(PHASE_ORDER):
        if canonical == p:
            return (i, phase_name)
    return (5.5, phase_name)  # unknown phases before Exclusions


def require_admin(request: Request):
    if not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=302)
    if request.session.get("user_role") != "admin":
        return RedirectResponse("/proposals", status_code=302)
    return None


# ---------- LIST ----------
@router.get("", response_class=HTMLResponse)
async def scope_library_list(
    request: Request,
    discipline: str = None,
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    query = db.query(ScopeParagraph).order_by(ScopeParagraph.discipline)
    if discipline and discipline in DISCIPLINES:
        query = query.filter(ScopeParagraph.discipline == discipline)

    paragraphs = query.all()

    # Group by discipline, then by phase within each discipline
    grouped: dict[str, dict[str, list]] = {}
    for p in paragraphs:
        disc = p.discipline
        phase = p.title or "General"
        grouped.setdefault(disc, {}).setdefault(phase, []).append(p)

    # Sort phases within each discipline
    for disc in grouped:
        grouped[disc] = dict(sorted(grouped[disc].items(), key=lambda x: _phase_sort_key(x[0])))

    # Usage counts: how many proposals reference each scope paragraph
    usage_rows = (
        db.query(DisciplineScopeParagraph.scope_paragraph_id, func.count(DisciplineScopeParagraph.id))
        .group_by(DisciplineScopeParagraph.scope_paragraph_id)
        .all()
    )
    usage_counts = {row[0]: row[1] for row in usage_rows}

    return templates.TemplateResponse("admin/scope_library.html", {
        "request": request,
        "user_name": request.session.get("user_name"),
        "user_role": request.session.get("user_role"),
        "grouped": grouped,
        "disciplines": DISCIPLINES,
        "active_discipline": discipline,
        "usage_counts": usage_counts,
    })


# ---------- CREATE ----------
@router.post("", response_class=HTMLResponse)
async def scope_library_create(
    request: Request,
    discipline: str = Form(...),
    title: str = Form(...),
    body_text: str = Form(...),
    tags: str = Form(""),
    is_default: bool = Form(False),
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    tags_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []

    db.add(ScopeParagraph(
        discipline=discipline,
        title=title,
        body_text=body_text,
        is_default=is_default,
        tags=tags_list,
    ))
    db.commit()
    return RedirectResponse("/admin/scope-library", status_code=302)


# ---------- EDIT ----------
@router.post("/{paragraph_id}/edit", response_class=HTMLResponse)
async def scope_library_edit(
    request: Request,
    paragraph_id: int,
    title: str = Form(...),
    body_text: str = Form(...),
    discipline: str = Form(...),
    tags: str = Form(""),
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    p = db.query(ScopeParagraph).filter(ScopeParagraph.id == paragraph_id).first()
    if p:
        p.title = title
        p.body_text = body_text
        p.discipline = discipline
        p.tags = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
        db.commit()
    return RedirectResponse("/admin/scope-library", status_code=302)


# ---------- DELETE ----------
@router.post("/{paragraph_id}/delete", response_class=HTMLResponse)
async def scope_library_delete(
    request: Request,
    paragraph_id: int,
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    p = db.query(ScopeParagraph).filter(ScopeParagraph.id == paragraph_id).first()
    if p:
        db.delete(p)
        db.commit()
    return RedirectResponse("/admin/scope-library", status_code=302)


# ---------- TOGGLE DEFAULT ----------
@router.post("/{paragraph_id}/toggle", response_class=HTMLResponse)
async def scope_library_toggle(
    request: Request,
    paragraph_id: int,
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    p = db.query(ScopeParagraph).filter(ScopeParagraph.id == paragraph_id).first()
    if p:
        p.is_default = not p.is_default
        db.commit()
    return RedirectResponse("/admin/scope-library", status_code=302)
