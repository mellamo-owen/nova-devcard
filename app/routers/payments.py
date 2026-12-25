import os
import uuid
import requests
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Payment
from app.auth import require_user
from app.config import settings
from app.notify import send_whatsapp_notification

router = APIRouter()


@router.get("/api/config")
def public_config():
    return {
        "bank_name": settings.BANK_NAME,
        "account_name": settings.BANK_ACCOUNT_NAME,
        "account_number": settings.BANK_ACCOUNT_NUMBER,
        "pro_price_kes": settings.PRO_PRICE_KES,
        "whatsapp": settings.WHATSAPP_NUMBER,
        "whatsapp_display": settings.WHATSAPP_DISPLAY,
    }


@router.post("/api/payments")
async def submit_payment(
    background_tasks: BackgroundTasks,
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

    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise HTTPException(500, "Storage not configured")

    content = await screenshot.read()
    ext = os.path.splitext(screenshot.filename or "")[1] or ".png"
    fname = f"{uuid.uuid4().hex}{ext}"
    bucket = settings.SUPABASE_BUCKET

    upload_url = f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/{bucket}/{fname}"
    headers = {
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": screenshot.content_type,
        "x-upsert": "true",
    }
    r = requests.post(upload_url, headers=headers, data=content, timeout=30)
    if r.status_code not in (200, 201):
        raise HTTPException(500, f"Upload failed: {r.status_code} {r.text[:200]}")

    public_url = f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/public/{bucket}/{fname}"

    payment = Payment(
        user_id=user.id,
        amount_kes=settings.PRO_PRICE_KES,
        mpesa_code=ref,
        screenshot_path=public_url,
        status="pending",
    )
    db.add(payment)
    db.commit()

    alert = (
        "Nova Dev Card - new payment slip\n"
        f"User: @{user.github_username}\n"
        f"Reference: {ref}\n"
        f"Amount: KES {settings.PRO_PRICE_KES}\n"
        f"Review: {settings.BASE_URL}/admin/login"
    )
    background_tasks.add_task(send_whatsapp_notification, alert)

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
