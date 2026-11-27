from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from ..core.config import settings
from .base import Base

is_sqlite = settings.database_url.startswith("sqlite")
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine_kwargs: dict = {
    "pool_pre_ping": True,
    "connect_args": connect_args,
    "future": True,
}

if not is_sqlite:
    # Production connection pool parameters for cloud PostgreSQL (Render, RDS, Supabase)
    engine_kwargs.update({
        "pool_recycle": 1800,
        "pool_size": 10,
        "max_overflow": 20,
    })

engine = create_engine(
    settings.database_url,
    **engine_kwargs,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables when migrations are not available (tests, ephemeral demo)."""
    from .. import models  # noqa: F401  (import registers mappers)

    Base.metadata.create_all(bind=engine)


def reset_db() -> None:
    from .. import models  # noqa: F401

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
