"""Database engine and session helpers."""

from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def create_database_engine(database_url: str) -> Engine:
    """Create an engine without opening a connection during application import."""
    if not database_url:
        raise ValueError("DATABASE_URL must be configured before database access.")
    return create_engine(database_url, pool_pre_ping=True)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create explicit transaction sessions for repositories and scripts."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)
