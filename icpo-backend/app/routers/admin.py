from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.office import Office
from app.models.client import Client

router = APIRouter(prefix="/admin", tags=["admin"])
templates = Jinja2Templates(directory="app/templates")


def require_admin(request: Request):
    if not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=302)
    if request.session.get("user_role") != "admin":
        return RedirectResponse("/proposals", status_code=302)
    return None


def _base_ctx(request: Request):
    return {
        "request": request,
        "user_name": request.session.get("user_name"),
        "user_role": request.session.get("user_role"),
    }


# ==================== OFFICES ====================

@router.get("/offices", response_class=HTMLResponse)
async def offices_list(request: Request, db: Session = Depends(get_db)):
    redirect = require_admin(request)
    if redirect:
        return redirect

    offices = db.query(Office).order_by(Office.name).all()
    ctx = _base_ctx(request)
    ctx["offices"] = offices
    return templates.TemplateResponse("admin/offices.html", ctx)


@router.post("/offices", response_class=HTMLResponse)
async def offices_create(
    request: Request,
    name: str = Form(...),
    contact_email: str = Form(""),
    accounting_contact_email: str = Form(""),
    marketing_contact_email: str = Form(""),
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    db.add(Office(
        name=name,
        contact_email=contact_email or None,
        accounting_contact_email=accounting_contact_email or None,
        marketing_contact_email=marketing_contact_email or None,
    ))
    db.commit()
    return RedirectResponse("/admin/offices", status_code=302)


@router.post("/offices/{office_id}/edit", response_class=HTMLResponse)
async def offices_edit(
    request: Request,
    office_id: int,
    name: str = Form(...),
    contact_email: str = Form(""),
    accounting_contact_email: str = Form(""),
    marketing_contact_email: str = Form(""),
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    office = db.query(Office).filter(Office.id == office_id).first()
    if office:
        office.name = name
        office.contact_email = contact_email or None
        office.accounting_contact_email = accounting_contact_email or None
        office.marketing_contact_email = marketing_contact_email or None
        db.commit()
    return RedirectResponse("/admin/offices", status_code=302)


@router.post("/offices/{office_id}/delete", response_class=HTMLResponse)
async def offices_delete(
    request: Request,
    office_id: int,
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    office = db.query(Office).filter(Office.id == office_id).first()
    if office:
        db.delete(office)
        db.commit()
    return RedirectResponse("/admin/offices", status_code=302)


# ==================== CLIENTS ====================

@router.get("/clients", response_class=HTMLResponse)
async def clients_list(request: Request, db: Session = Depends(get_db)):
    redirect = require_admin(request)
    if redirect:
        return redirect

    clients = db.query(Client).order_by(Client.name).all()
    ctx = _base_ctx(request)
    ctx["clients"] = clients
    return templates.TemplateResponse("admin/clients.html", ctx)


@router.post("/clients", response_class=HTMLResponse)
async def clients_create(
    request: Request,
    name: str = Form(...),
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    db.add(Client(name=name))
    db.commit()
    return RedirectResponse("/admin/clients", status_code=302)


@router.post("/clients/{client_id}/edit", response_class=HTMLResponse)
async def clients_edit(
    request: Request,
    client_id: int,
    name: str = Form(...),
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    client = db.query(Client).filter(Client.id == client_id).first()
    if client:
        client.name = name
        db.commit()
    return RedirectResponse("/admin/clients", status_code=302)


@router.post("/clients/{client_id}/delete", response_class=HTMLResponse)
async def clients_delete(
    request: Request,
    client_id: int,
    db: Session = Depends(get_db),
):
    redirect = require_admin(request)
    if redirect:
        return redirect

    client = db.query(Client).filter(Client.id == client_id).first()
    if client:
        db.delete(client)
        db.commit()
    return RedirectResponse("/admin/clients", status_code=302)
