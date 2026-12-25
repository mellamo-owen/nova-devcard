import os
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Body
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Payment
from app.auth import require_admin

router = APIRouter()


@router.get("/api/admin/overview")
def admin_overview(_: bool = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    payments = db.query(Payment).order_by(Payment.created_at.desc()).all()

    total_users = len(users)
    pro_users = sum(1 for u in users if u.is_pro)
    free_users = total_users - pro_users

    pending = [p for p in payments if p.status == "pending"]
    approved = [p for p in payments if p.status == "approved"]
    rejected = [p for p in payments if p.status == "rejected"]
    revenue = sum(p.amount_kes or 0 for p in approved)

    # Last 7 days revenue / payments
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
            "created_at": u.created_at,
        }
        for u in users[:8]
    ]

    def serialize_payment(p):
        u = db.get(User, p.user_id)
        return {
            "id": p.id,
            "user": u.github_username if u else "?",
            "amount_kes": p.amount_kes,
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
        out.append({
            "id": p.id,
            "user": u.github_username if u else "?",
            "amount_kes": p.amount_kes,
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
    p.status = "approved"
    p.reviewed_at = datetime.utcnow()
    user = db.get(User, p.user_id)
    if user:
        user.is_pro = True
        user.pro_expires_at = datetime.utcnow() + timedelta(days=365)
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
    new_val = payload.get("is_pro")
    user.is_pro = (not user.is_pro) if new_val is None else bool(new_val)
    if user.is_pro:
        user.pro_expires_at = datetime.utcnow() + timedelta(days=365)
    db.commit()
    return {"ok": True, "is_pro": user.is_pro}
