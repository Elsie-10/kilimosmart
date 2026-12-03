
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

DATABASE_URL = settings.DATABASE_URL

# SQLite-specific configuration
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

# Supabase PostgreSQL configuration
elif DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg2://")):
    connect_args = {
        "sslmode": "require",
        "options": "-csearch_path=public,extensions"
    }

else:
    connect_args = {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=1800
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
