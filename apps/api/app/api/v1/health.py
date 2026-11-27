from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.session import get_db
from ...integrations.llm.factory import get_llm_provider

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {
        "status": "healthy",
        "app_env": settings.app_env,
        "llm_provider": get_llm_provider().name,
        "demo_mode": settings.demo_mode,
    }
