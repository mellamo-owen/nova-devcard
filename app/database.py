import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool
from app.config import settings

db_url = (settings.DATABASE_URL or "").strip()

if db_url.startswith("postgres://"):
    db_url = "postgresql+psycopg2://" + db_url[len("postgres://"):]
elif db_url.startswith("postgresql://"):
    db_url = "postgresql+psycopg2://" + db_url[len("postgresql://"):]

is_sqlite = db_url.startswith("sqlite")

# On Vercel, if DB URL is missing/invalid, use /tmp so app still boots for testing
if os.getenv("VERCEL") and (not db_url or not (is_sqlite or db_url.startswith("postgresql"))):
    db_url = "sqlite:////tmp/nova.db"
    is_sqlite = True

if is_sqlite:
    path = db_url[len("sqlite:///"):]
    parent = os.path.dirname(path)
    if parent and parent != ".":
        try:
            os.makedirs(parent, exist_ok=True)
        except OSError:
            pass
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
else:
    if "sslmode=" not in db_url:
        sep = "&" if "?" in db_url else "?"
        db_url = f"{db_url}{sep}sslmode=require"
    engine = create_engine(db_url, poolclass=NullPool, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
