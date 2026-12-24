from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.auth import require_user
from app.security import decrypt_token
from app.github_installer import install_devcard
from app.config import settings

router = APIRouter()

@router.get("/api/me")
def me(user: User = Depends(require_user)):
    return {
        "github_username": user.github_username,
        "name": user.name,
        "avatar_url": user.avatar_url,
        "is_pro": user.is_pro,
        "pro_expires_at": user.pro_expires_at,
    }

@router.post("/api/install")
def install_card(
    payload: dict = Body(default={}),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    token = decrypt_token(user.github_token)
    if not token:
        raise HTTPException(400, "GitHub token missing. Sign in with GitHub again.")

    theme = payload.get("theme", "dark")
    crop = payload.get("crop", "face")

    try:
        install_devcard(
            username=user.github_username,
            token=token,
            base_url=settings.BASE_URL,
            theme=theme,
            crop=crop,
        )
    except Exception as e:
        raise HTTPException(500, str(e))

    user.profile_repo_ready = True
    user.last_synced_at = datetime.utcnow()
    db.commit()
    return {"ok": True, "message": "Nova Dev Card installed. README auto-updates daily."}
