from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.auth import require_user
from app.security import decrypt_token
from app.github_installer import install_devcard
from app.config import settings, PLANS
from app.tiers import resolve_user_tier, tier_label

router = APIRouter()


@router.get("/api/me")
def me(user: User = Depends(require_user), db: Session = Depends(get_db)):
    tier, expired_now, previous_tier = resolve_user_tier(user, db)
    expired_message = None
    if expired_now:
        prev_name = PLANS.get(previous_tier, {}).get("name", "Paid tier")
        expired_message = (
            f"Your {prev_name} has expired and your account is back on Free tier. "
            "Pay to continue enjoying your current tier."
        )

    return {
        "github_username": user.github_username,
        "name": user.name,
        "avatar_url": user.avatar_url,
        "is_pro": tier != "free",
        "tier": tier,
        "tier_label": tier_label(tier),
        "pro_expires_at": user.pro_expires_at,
        "expired": bool(expired_now or user.expired_at and tier == "free"),
        "expired_now": bool(expired_now),
        "expired_message": expired_message,
        "last_expired_tier": user.last_expired_tier,
        "plans": PLANS,
    }


@router.post("/api/install")
def install_card(
    payload: dict = Body(default={}),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    tier, _, _ = resolve_user_tier(user, db)
    if tier not in ("pro100", "pro700"):
        raise HTTPException(
            403,
            "Auto-update installation is available on Pro Monthly (KES 100/mo) and Pro Yearly (KES 700/yr)."
        )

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
