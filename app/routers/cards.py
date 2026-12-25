from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.card_generator import generate_svg
from app.config import settings
from app.tiers import resolve_user_tier

router = APIRouter()


@router.get("/api/card/{username}")
def card(
    username: str,
    theme: str = Query("dark"),
    crop: str = Query("face"),
    ascii: bool = Query(True),
    tagline: str = Query(""),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.github_username == username).first()
    tier, expired_now, _ = resolve_user_tier(user, db) if user else ("free", False, None)
    is_pro = tier in ("plus50", "pro100", "pro700")
    svg = generate_svg(
        username=username,
        theme_name=theme,
        ascii_mode=ascii,
        crop=crop,
        tagline=tagline,
        is_pro=is_pro,
        token=settings.GITHUB_TOKEN,
        tier=tier,
    )
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=1800"},
    )
