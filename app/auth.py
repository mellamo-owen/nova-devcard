import secrets
import time
import requests
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.config import settings
from app.security import encrypt_token

router = APIRouter()

@router.get("/auth/github/login")
def github_login(request: Request):
    if not settings.GITHUB_CLIENT_ID:
        raise HTTPException(500, "GITHUB_CLIENT_ID not set in .env")
    state = secrets.token_urlsafe(16)
    request.session["oauth_state"] = state
    url = (
        "https://github.com/login/oauth/authorize"
        f"?client_id={settings.GITHUB_CLIENT_ID}"
        f"&redirect_uri={settings.BASE_URL}/auth/github/callback"
        "&scope=read:user%20user:email%20public_repo%20workflow"
        f"&state={state}"
    )
    return RedirectResponse(url)

@router.get("/auth/github/callback")
def github_callback(request: Request, code: str, state: str, db: Session = Depends(get_db)):
    if state != request.session.get("oauth_state"):
        raise HTTPException(400, "Invalid OAuth state")

    token_res = requests.post(
        "https://github.com/login/oauth/access_token",
        data={
            "client_id": settings.GITHUB_CLIENT_ID,
            "client_secret": settings.GITHUB_CLIENT_SECRET,
            "code": code,
        },
        headers={"Accept": "application/json"},
        timeout=15,
    )
    token_data = token_res.json()
    token = token_data.get("access_token")
    if not token:
        raise HTTPException(400, f"OAuth failed: {token_data}")

    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    gh = requests.get("https://api.github.com/user", headers=headers, timeout=15).json()

    email = gh.get("email")
    if not email:
        er = requests.get("https://api.github.com/user/emails", headers=headers, timeout=15)
        if er.status_code == 200:
            for e in er.json():
                if e.get("primary"):
                    email = e.get("email")
                    break

    encrypted = encrypt_token(token)
    user = db.query(User).filter(User.github_username == gh["login"]).first()
    if not user:
        user = User(
            github_username=gh["login"],
            github_id=str(gh["id"]),
            name=gh.get("name"),
            avatar_url=gh.get("avatar_url"),
            email=email,
            github_token=encrypted,
        )
        db.add(user)
    else:
        user.name = gh.get("name")
        user.avatar_url = gh.get("avatar_url")
        user.email = email
        user.github_token = encrypted

    db.commit()
    db.refresh(user)
    request.session["user_id"] = user.id
    return RedirectResponse("/dashboard.html")

_ADMIN_ATTEMPTS = {}

@router.post("/auth/admin/login")
def admin_login(request: Request, payload: dict):
    ip = request.client.host if request.client else "unknown"
    now = time.time()

    for k in list(_ADMIN_ATTEMPTS.keys()):
        if now - _ADMIN_ATTEMPTS[k]["first"] > 300:
            del _ADMIN_ATTEMPTS[k]

    rec = _ADMIN_ATTEMPTS.get(ip)
    if rec and rec["count"] >= 5:
        raise HTTPException(429, "Too many attempts. Try again in 5 minutes.")

    if payload.get("password") != settings.ADMIN_PASSWORD:
        if not rec:
            _ADMIN_ATTEMPTS[ip] = {"count": 1, "first": now}
        else:
            rec["count"] += 1
        raise HTTPException(401, "Wrong password")

    request.session["is_admin"] = True
    _ADMIN_ATTEMPTS.pop(ip, None)
    return {"ok": True}

@router.post("/auth/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}

def require_user(request: Request, db: Session = Depends(get_db)) -> User:
    uid = request.session.get("user_id")
    if not uid:
        raise HTTPException(401, "Not logged in")
    user = db.get(User, uid)
    if not user:
        raise HTTPException(401, "User not found")
    return user

def require_admin(request: Request):
    if not request.session.get("is_admin"):
        raise HTTPException(403, "Admin only")
    return True
