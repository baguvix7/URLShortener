"""
database.py
-----------
SQLAlchemy engine and session setup.

Uses a single SQLite file by default. To switch to PostgreSQL, change
DATABASE_URL in .env — no code changes required here.

The `connect_args={"check_same_thread": False}` flag is SQLite-specific;
it is safe for FastAPI because SQLAlchemy manages connection pooling and
we never share a single connection across threads directly.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings


# SQLite needs check_same_thread=False; other drivers ignore this kwarg
_connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)

engine = create_engine(settings.database_url, connect_args=_connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base — all ORM models inherit from this."""
    pass


def get_db():
    """FastAPI dependency that yields a database session per request.

    The session is always closed in the finally block, even if the
    route handler raises an exception.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
