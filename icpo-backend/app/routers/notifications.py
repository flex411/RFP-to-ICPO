from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.notifications import get_notifications_for_user, get_unread_count, mark_read

router = APIRouter(prefix="/notifications", tags=["notifications"])
templates = Jinja2Templates(directory="app/templates")


def require_login(request: Request):
    if not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=302)
    return None


# ---------- LIST ----------
@router.get("", response_class=HTMLResponse)
async def notification_list(request: Request, db: Session = Depends(get_db)):
    redirect = require_login(request)
    if redirect:
        return redirect

    user_role = request.session.get("user_role", "")
    user_email = request.session.get("user_email", "")

    notifications = get_notifications_for_user(db, user_role, user_email)
    unread = get_unread_count(db, user_role, user_email)

    return templates.TemplateResponse("notifications/list.html", {
        "request": request,
        "user_name": request.session.get("user_name"),
        "user_role": user_role,
        "notifications": notifications,
        "unread_count": unread,
    })


# ---------- MARK READ ----------
@router.post("/{notification_id}/read", response_class=HTMLResponse)
async def notification_mark_read(
    request: Request, notification_id: int, db: Session = Depends(get_db)
):
    redirect = require_login(request)
    if redirect:
        return redirect

    mark_read(db, notification_id)
    return RedirectResponse("/notifications", status_code=302)


# ---------- UNREAD COUNT (HTMX fragment) ----------
@router.get("/count", response_class=HTMLResponse)
async def notification_count(request: Request, db: Session = Depends(get_db)):
    if not request.session.get("user_id"):
        return HTMLResponse("")

    user_role = request.session.get("user_role", "")
    user_email = request.session.get("user_email", "")
    count = get_unread_count(db, user_role, user_email)

    if count > 0:
        return HTMLResponse(
            f'<span class="absolute -top-1 -right-1 bg-so-orange text-white text-xs rounded-full w-4 h-4 flex items-center justify-center">{count}</span>'
        )
    return HTMLResponse("")
