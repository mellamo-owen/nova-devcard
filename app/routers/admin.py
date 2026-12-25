import os
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Body
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Payment
from app.auth import require_admin
from app.config import PLANS

router = APIRouter()


@router.get("/api/admin/overview")
def admin_overview(_: bool = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    payments = db.query(Payment).order_by(Payment.created_at.desc()).all()

    total_users = len(users)
    pro_users = sum(1 for u in users if u.is_pro)
    free_users = total_users - pro_users

    tier_counts = {"free": 0, "plus50": 0, "pro100": 0, "pro700": 0}
    for u in users:
        t = u.tier if u.tier in tier_counts else ("pro700" if u.is_pro else "free")
        tier_counts[t] = tier_counts.get(t, 0) + 1

    pending = [p for p in payments if p.status == "pending"]
    approved = [p for p in payments if p.status == "approved"]
    rejected = [p for p in payments if p.status == "rejected"]
    revenue = sum(p.amount_kes or 0 for p in approved)

    today = datetime.utcnow().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    daily = []
    for d in days:
        day_payments = [
            p for p in payments
            if p.created_at and getattr(p.created_at, "date", lambda: None)() == d
        ]
        rev = sum((p.amount_kes or 0) for p in day_payments if p.status == "approved")
        daily.append({
            "date": d.isoformat(),
            "label": d.strftime("%a"),
            "revenue": rev,
            "count": len(day_payments),
        })

    recent_users = [
        {
            "username": u.github_username,
            "name": u.name or u.github_username,
            "avatar_url": u.avatar_url,
            "email": u.email or "",
            "is_pro": bool(u.is_pro),
            "tier": u.tier or ("pro700" if u.is_pro else "free"),
            "tier_label": PLANS.get(u.tier or ("pro700" if u.is_pro else "free"), PLANS["free"])["name"],
            "created_at": u.created_at,
        }
        for u in users[:8]
    ]

    def serialize_payment(p):
        u = db.get(User, p.user_id)
        plan_key = p.plan or "pro700"
        plan_cfg = PLANS.get(plan_key, PLANS["pro700"])
        return {
            "id": p.id,
            "user": u.github_username if u else "?",
            "amount_kes": p.amount_kes,
            "plan": plan_key,
            "plan_name": plan_cfg["name"],
            "duration_days": p.duration_days or plan_cfg["days"],
            "mpesa_code": p.mpesa_code,
            "status": p.status,
            "screenshot_url": f"/api/admin/payments/{p.id}/screenshot",
            "created_at": p.created_at,
            "reviewed_at": p.reviewed_at,
            "admin_note": p.admin_note,
        }

    return {
        "stats": {
            "total_users": total_users,
            "pro_users": pro_users,
            "free_users": free_users,
            "tier_counts": tier_counts,
            "pending_count": len(pending),
            "approved_count": len(approved),
            "rejected_count": len(rejected),
            "total_revenue_kes": revenue,
            "total_payments": len(payments),
        },
        "charts": {
            "daily": daily,
            "status": {
                "pending": len(pending),
                "approved": len(approved),
                "rejected": len(rejected),
            },
            "users": {
                "pro": pro_users,
                "free": free_users,
            },
        },
        "recent_users": recent_users,
        "pending_payments": [serialize_payment(p) for p in pending],
        "all_payments": [serialize_payment(p) for p in payments[:25]],
    }


@router.get("/api/admin/payments")
def admin_list(status: str | None = None, _: bool = Depends(require_admin), db: Session = Depends(get_db)):
    q = db.query(Payment)
    if status:
        q = q.filter(Payment.status == status)
    rows = q.order_by(Payment.created_at.desc()).all()
    out = []
    for p in rows:
        u = db.get(User, p.user_id)
        plan_key = p.plan or "pro700"
        out.append({
            "id": p.id,
            "user": u.github_username if u else "?",
            "amount_kes": p.amount_kes,
            "plan": plan_key,
            "plan_name": PLANS.get(plan_key, PLANS["pro700"])["name"],
            "mpesa_code": p.mpesa_code,
            "status": p.status,
            "screenshot_url": f"/api/admin/payments/{p.id}/screenshot",
            "created_at": p.created_at,
            "reviewed_at": p.reviewed_at,
            "admin_note": p.admin_note,
        })
    return out


@router.get("/api/admin/payments/{pid}/screenshot")
def admin_screenshot(pid: int, _: bool = Depends(require_admin), db: Session = Depends(get_db)):
    p = db.get(Payment, pid)
    if not p or not p.screenshot_path:
        raise HTTPException(404)
    if p.screenshot_path.startswith("http"):
        return RedirectResponse(p.screenshot_path)
    path = os.path.join("uploads", p.screenshot_path)
    if not os.path.exists(path):
        raise HTTPException(404, "File missing")
    return FileResponse(path)


@router.post("/api/admin/payments/{pid}/approve")
def approve(pid: int, payload: dict = Body(default={}), _: bool = Depends(require_admin), db: Session = Depends(get_db)):
    p = db.get(Payment, pid)
    if not p:
        raise HTTPException(404)
    if p.status != "pending":
        raise HTTPException(400, "Already reviewed")

    plan_key = p.plan or "pro700"
    plan_cfg = PLANS.get(plan_key, PLANS["pro700"])
    days = p.duration_days or plan_cfg["days"] or 30

    p.status = "approved"
    p.reviewed_at = datetime.utcnow()

    user = db.get(User, p.user_id)
    if user:
        now = datetime.utcnow()
        base = user.pro_expires_at if (user.is_pro and user.pro_expires_at and user.pro_expires_at > now) else now
        user.tier = plan_key
        user.is_pro = True
        user.pro_expires_at = base + timedelta(days=days)
        user.last_expired_tier = None
    db.commit()
    return {"ok": True}


@router.post("/api/admin/payments/{pid}/reject")
def reject(pid: int, payload: dict = Body(default={}), _: bool = Depends(require_admin), db: Session = Depends(get_db)):
    p = db.get(Payment, pid)
    if not p:
        raise HTTPException(404)
    if p.status != "pending":
        raise HTTPException(400, "Already reviewed")
    p.status = "rejected"
    p.admin_note = payload.get("note", "Payment could not be verified")
    p.reviewed_at = datetime.utcnow()
    db.commit()
    return {"ok": True}


@router.post("/api/admin/user/{username}/toggle-pro")
def toggle_pro(username: str, payload: dict = Body(default={}), _: bool = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.github_username == username).first()
    if not user:
        raise HTTPException(404, "User not found")

    requested_tier = payload.get("tier")
    if requested_tier in PLANS:
        if requested_tier == "free":
            user.is_pro = False
            user.tier = "free"
            user.pro_expires_at = None
        else:
            cfg = PLANS[requested_tier]
            user.is_pro = True
            user.tier = requested_tier
            user.pro_expires_at = datetime.utcnow() + timedelta(days=cfg["days"])
    else:
        user.is_pro = not user.is_pro
        if user.is_pro:
            user.tier = "pro100"
            user.pro_expires_at = datetime.utcnow() + timedelta(days=30)
        else:
            user.tier = "free"
            user.pro_expires_at = None

    db.commit()
    return {"ok": True, "is_pro": user.is_pro, "tier": user.tier}
