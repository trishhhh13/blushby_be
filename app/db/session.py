from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

from fastapi import HTTPException, status
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine | None:
    """Create and cache the SQLAlchemy engine if DATABASE_URL is configured."""
    settings = get_settings()
    if not settings.database_url:
        return None
    return create_engine(settings.database_url, pool_pre_ping=True)


def get_session_factory() -> sessionmaker[Session] | None:
    """Return a sessionmaker bound to the configured engine, if any."""
    engine = get_engine()
    if engine is None:
        return None
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session for FastAPI route dependencies."""
    session_factory = get_session_factory()
    if session_factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured.",
        )
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> str:
    """Verify PostgreSQL connectivity; returns 'ok', 'not_configured', or raises."""
    engine = get_engine()
    if engine is None:
        return "not_configured"
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return "ok"
