from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    github_username = Column(String, unique=True, index=True, nullable=False)
    github_id = Column(String)
    name = Column(String)
    avatar_url = Column(String)
    email = Column(String)
    github_token = Column(Text, nullable=True)

    is_pro = Column(Boolean, default=False)
    tier = Column(String, default="free")  # free | plus50 | pro100 | pro700
    pro_expires_at = Column(DateTime, nullable=True)
    last_expired_tier = Column(String, nullable=True)
    expired_at = Column(DateTime, nullable=True)

    profile_repo_ready = Column(Boolean, default=False)
    last_synced_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    amount_kes = Column(Integer)
    plan = Column(String, default="pro700")
    duration_days = Column(Integer, default=365)
    mpesa_code = Column(String)
    screenshot_path = Column(String)
    status = Column(String, default="pending")
    admin_note = Column(Text, default="")
    created_at = Column(DateTime, server_default=func.now())
    reviewed_at = Column(DateTime, nullable=True)


class AdminSetting(Base):
    __tablename__ = "admin_settings"

    id = Column(Integer, primary_key=True)
    key = Column(String, unique=True, index=True, nullable=False)
    value = Column(Text)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
