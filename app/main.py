from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from app.database import engine, Base
from app.config import settings
from app.auth import router as auth_router
from app.routers import cards, users, payments, admin

Base.metadata.create_all(bind=engine)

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

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/dashboard.html")
def dashboard_page():
    return FileResponse("static/dashboard.html")

@app.get("/checkout.html")
def checkout_page():
    return FileResponse("static/checkout.html")

@app.get("/admin")
def admin_root():
    return RedirectResponse("/admin/login")

@app.get("/admin/login")
def admin_login_page():
    return FileResponse(
        "static/admin.html",
        headers={"X-Robots-Tag": "noindex, nofollow"}
    )
