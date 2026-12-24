from datetime import datetime
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.card_generator import generate_svg
from app.config import settings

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
    is_pro = bool(
        user
        and user.is_pro
        and (user.pro_expires_at is None or user.pro_expires_at > datetime.utcnow())
    )
    svg = generate_svg(username, theme, ascii, crop, tagline, is_pro, settings.GITHUB_TOKEN)
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=1800"},
    )
