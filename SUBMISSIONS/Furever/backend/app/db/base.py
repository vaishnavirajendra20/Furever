"""SQLAlchemy declarative base and engine.

SQLite for local development. Everything here is written against SQLAlchemy rather than
raw SQL so the move to PostgreSQL at public deployment is a connection-string change plus
an Alembic run - see PROJECT_ROADMAP.md section 4.

No tables are defined yet. The breed feature database arrives in Part 7; Part 1 only
establishes the plumbing and a baseline migration to build on.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import get_settings

settings = get_settings()

# check_same_thread is a SQLite-only concession to FastAPI's threadpool.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


__all__ = ["Base", "SessionLocal", "engine"]
