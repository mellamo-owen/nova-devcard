from datetime import datetime
from app.config import PLANS

PAID_TIERS = ("plus50", "pro100", "pro700")


def tier_label(tier: str) -> str:
    return PLANS.get(tier, PLANS["free"])["name"]


def resolve_user_tier(user, db):
    """
    Returns (tier, expired_now, previous_tier).
    If a paid tier has passed its expiry time, it downgrades to free and commits.
    """
    if not user:
        return "free", False, None

    now = datetime.utcnow()
    tier = user.tier or ("pro700" if user.is_pro else "free")

    if user.is_pro and user.pro_expires_at and user.pro_expires_at <= now:
        previous = tier if tier in PAID_TIERS else "pro700"
        user.is_pro = False
        user.tier = "free"
        user.last_expired_tier = previous
        user.expired_at = now
        user.pro_expires_at = None
        db.commit()
        db.refresh(user)
        return "free", True, previous

    if tier in PAID_TIERS and user.is_pro:
        return tier, False, None

    if user.is_pro and tier == "free":
        return "pro700", False, None

    return "free", False, None


def tier_permissions(tier: str):
    if tier == "plus50":
        return {
            "watermark": False,
            "themes": {"dark", "light", "glass", "tokyo"},
            "tagline": True,
            "auto_update": False,
            "priority": False,
        }
    if tier in ("pro100", "pro700"):
        return {
            "watermark": False,
            "themes": {"dark", "light", "glass", "tokyo", "matrix"},
            "tagline": True,
            "auto_update": True,
            "priority": True,
        }
    return {
        "watermark": True,
        "themes": {"dark", "light", "glass"},
        "tagline": False,
        "auto_update": False,
        "priority": False,
    }
