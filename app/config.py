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

PLANS = {
    "free": {
        "key": "free",
        "name": "Free",
        "price_kes": 0,
        "days": 0,
        "period": "forever",
        "badge": "STARTER",
        "desc": "Everything you need to stand out on GitHub without spending a shilling.",
        "features": [
            "Neofetch ASCII card",
            "Dark, Light & Nova Glass themes",
            "Live GitHub stats preview",
            "Small footer watermark",
        ],
        "cta": "Use free",
    },
    "plus50": {
        "key": "plus50",
        "name": "Plus Monthly",
        "price_kes": 50,
        "days": 30,
        "period": "per month",
        "badge": "MONTHLY",
        "desc": "Clean card without watermark, Tokyo Night theme and a custom tagline.",
        "features": [
            "Everything in Free",
            "No watermark",
            "Tokyo Night theme",
            "Custom tagline",
            "Billed every 30 days",
        ],
        "cta": "Get Plus",
    },
    "pro100": {
        "key": "pro100",
        "name": "Pro Monthly",
        "price_kes": 100,
        "days": 30,
        "period": "per month",
        "badge": "PRO MONTHLY",
        "desc": "Full power: Matrix theme, face crop control and daily auto-updates to your repo.",
        "features": [
            "Everything in Plus",
            "Matrix theme",
            "Face crop control (face / center / full)",
            "One-click Auto-Update to GitHub repo",
            "Priority admin approval",
            "Billed every 30 days",
        ],
        "cta": "Get Pro Monthly",
    },
    "pro700": {
        "key": "pro700",
        "name": "Pro Yearly",
        "price_kes": 700,
        "days": 365,
        "period": "per year",
        "badge": "SAVE 30%",
        "desc": "Serious profile card for serious developers. Best value, billed once a year.",
        "features": [
            "Everything in Pro Monthly",
            "365 days uninterrupted Pro",
            "Save 30% vs paying monthly",
            "Priority admin approval",
        ],
        "cta": "Get Pro Yearly",
    },
}

PLAN_ORDER = ["free", "plus50", "pro100", "pro700"]
