from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func

from app.database import get_db
from app.models.proposal import Proposal
from app.models.discipline import DisciplineSection

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def require_login(request: Request):
    if not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=302)
    return None


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    proposal_count = db.query(sa_func.count(Proposal.id)).scalar() or 0
    draft_count = db.query(sa_func.count(Proposal.id)).filter(Proposal.status == "draft").scalar() or 0
    awarded_count = db.query(sa_func.count(Proposal.id)).filter(Proposal.status == "awarded").scalar() or 0
    sent_count = db.query(sa_func.count(Proposal.id)).filter(Proposal.status == "sent_to_client").scalar() or 0
    pending_sections = db.query(sa_func.count(DisciplineSection.id)).filter(
        DisciplineSection.status.in_(["invited", "accepted"])
    ).scalar() or 0

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user_name": request.session.get("user_name"),
        "user_role": request.session.get("user_role"),
        "proposal_count": proposal_count,
        "draft_count": draft_count,
        "awarded_count": awarded_count,
        "sent_count": sent_count,
        "pending_sections": pending_sections,
    })


@router.get("/health")
async def health():
    return {"status": "ok"}
