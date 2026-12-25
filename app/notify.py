import logging
import requests
from app.config import settings

logger = logging.getLogger("nova.notify")


def send_whatsapp_notification(message: str) -> bool:
    api_key = (settings.PINGWA_API_KEY or "").strip()
    if not api_key:
        logger.info("WhatsApp notify skipped: PINGWA_API_KEY not set")
        return False

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "to": "me",
        "text": message,
    }

    try:
        r = requests.post(
            "https://api.pingwa.dev/v1/send",
            headers=headers,
            json=payload,
            timeout=10,
        )
        if r.status_code not in (200, 201):
            logger.warning("Pingwa error %s: %s", r.status_code, r.text[:200])
            return False
        return True
    except Exception as e:
        logger.warning("Pingwa notify failed: %s", e)
        return False
