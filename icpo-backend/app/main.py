from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.database import engine
from app.models import *  # noqa: F401,F403 – registers all models with Base
from app.database import Base
from app.routers import auth, main as main_router, proposals, disciplines, scope_library, notifications, icpo, admin
from app.routers import api as api_router

# Create all tables on startup (Alembic handles migrations; this is a fallback)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="ICPO", version="0.1.0")

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY,
    session_cookie=settings.SESSION_COOKIE_NAME,
    max_age=settings.SESSION_MAX_AGE,
    https_only=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth.router)
app.include_router(main_router.router)
app.include_router(proposals.router)
app.include_router(disciplines.router)
app.include_router(scope_library.router)
app.include_router(notifications.router)
app.include_router(icpo.router)
app.include_router(admin.router)
app.include_router(api_router.router)
