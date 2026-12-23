from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def migrate_profile_columns():
    """Add missing profile fields to an existing users table; never drop or recreate it.
    Intended for the existing local PostgreSQL/SQLite starter with one app process.
    """
    ddl = {
        "phone": "VARCHAR(32) NOT NULL DEFAULT ''",
        "bio": "TEXT NOT NULL DEFAULT ''",
        "profile_photo": "TEXT",
        "theme": "VARCHAR(12) NOT NULL DEFAULT 'light'",
        "currency": "VARCHAR(3) NOT NULL DEFAULT 'INR'",
        "updated_at": "TIMESTAMP",
        "token_version": "INTEGER NOT NULL DEFAULT 0",
    }
    with engine.begin() as conn:
        # PostgreSQL lock prevents startup race across workers.
        if conn.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(67130921)"))
        existing = {c["name"] for c in inspect(conn).get_columns("users")}
        for column, definition in ddl.items():
            if column not in existing:
                conn.execute(text(f'ALTER TABLE users ADD COLUMN "{column}" {definition}'))
