import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.database import engine, Base, ensure_schema
from app.config import settings
from app.auth import router as auth_router
from app.routers import cards, users, payments, admin

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

# Initialize database tables and run safe schema migrations
try:
    Base.metadata.create_all(bind=engine)
    ensure_schema()
except Exception as e:
    print("DB init warning:", e)

# IMPORTANT: Vercel requires this top-level variable to be named "app"
app = FastAPI(title="Nova Dev Card")

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY,
    same_site="lax",
    https_only=settings.BASE_URL.startswith("https"),
)

app.include_router(auth_router)
app.include_router(cards.router)
app.include_router(users.router)
app.include_router(payments.router)
app.include_router(admin.router)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def home():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/dashboard.html")
def dashboard_page():
    return FileResponse(str(STATIC_DIR / "dashboard.html"))


@app.get("/checkout.html")
def checkout_page():
    return FileResponse(str(STATIC_DIR / "checkout.html"))


@app.get("/inquiry.html")
def inquiry_page():
    return FileResponse(str(STATIC_DIR / "inquiry.html"))


@app.get("/inquiry")
def inquiry_redir():
    return RedirectResponse("/inquiry.html")


@app.get("/admin")
def admin_root():
    return RedirectResponse("/admin/login")


@app.get("/admin/login")
def admin_login_page():
    return FileResponse(
        str(STATIC_DIR / "admin.html"),
        headers={"X-Robots-Tag": "noindex, nofollow"},
    )
