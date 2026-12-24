import base64
import hashlib
from cryptography.fernet import Fernet, InvalidToken
from app.config import settings

def _get_fernet():
    key = settings.TOKEN_ENCRYPTION_KEY.strip()
    if not key:
        digest = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
        key = base64.urlsafe_b64encode(digest).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)

def encrypt_token(token: str | None) -> str | None:
    if not token:
        return None
    return _get_fernet().encrypt(token.encode()).decode()

def decrypt_token(encrypted: str | None) -> str | None:
    if not encrypted:
        return None
    try:
        return _get_fernet().decrypt(encrypted.encode()).decode()
    except InvalidToken:
        return None
