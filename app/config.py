import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID", "")
    GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET", "")
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
    BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    TOKEN_ENCRYPTION_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
    ADMIN_RECOVERY_KEY = os.getenv("ADMIN_RECOVERY_KEY", "nova-recovery-0723510672")

    BANK_NAME = os.getenv("BANK_NAME", "PostBank")
    BANK_ACCOUNT_NAME = os.getenv("BANK_ACCOUNT_NAME", "Mickowen Khaseke")
    BANK_ACCOUNT_NUMBER = os.getenv("BANK_ACCOUNT_NUMBER", "0025060062865")

    WHATSAPP_NUMBER = os.getenv("WHATSAPP_NUMBER", "254723510672")
    WHATSAPP_DISPLAY = os.getenv("WHATSAPP_DISPLAY", "0723510672")
    PINGWA_API_KEY = os.getenv("PINGWA_API_KEY", "")

    PRO_PRICE_KES = int(os.getenv("PRO_PRICE_KES", "700"))
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./nova.db")

    SUPABASE_URL = os.getenv("SUPABASE_URL", "")
    SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "receipts")


settings = Settings()
