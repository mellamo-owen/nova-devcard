import os
import uuid
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Payment
from app.auth import require_user
from app.config import settings

router = APIRouter()

@router.get("/api/config")
def public_config():
    return {
        "bank_name": settings.BANK_NAME,
        "account_name": settings.BANK_ACCOUNT_NAME,
        "account_number": settings.BANK_ACCOUNT_NUMBER,
        "pro_price_kes": settings.PRO_PRICE_KES,
    }

@router.post("/api/payments")
async def submit_payment(
    reference: str = Form(...),
    screenshot: UploadFile = File(...),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    if not screenshot.content_type or not screenshot.content_type.startswith("image/"):
        raise HTTPException(400, "Receipt must be an image")

    ref = reference.strip().upper()
    if len(ref) < 4:
        raise HTTPException(400, "Enter a valid bank transaction reference")

    os.makedirs("uploads", exist_ok=True)
    ext = os.path.splitext(screenshot.filename or "")[1] or ".png"
    fname = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join("uploads", fname), "wb") as f:
        shutil.copyfileobj(screenshot.file, f)

    # Reuse existing DB column mpesa_code to store bank reference
    payment = Payment(
        user_id=user.id,
        amount_kes=settings.PRO_PRICE_KES,
        mpesa_code=ref,
        screenshot_path=fname,
        status="pending",
    )
    db.add(payment)
    db.commit()
    return {"ok": True, "message": "Bank deposit submitted. Admin will verify shortly."}

@router.get("/api/payments/me")
def my_payments(user: User = Depends(require_user), db: Session = Depends(get_db)):
    rows = db.query(Payment).filter(Payment.user_id == user.id).order_by(Payment.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "amount_kes": p.amount_kes,
            "reference": p.mpesa_code,
            "status": p.status,
            "admin_note": p.admin_note,
            "created_at": p.created_at,
        }
        for p in rows
    ]
