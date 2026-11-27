from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ...core.config import settings
from ...database.session import get_db
from ...services import ConfigurationService

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    config = ConfigurationService(db)
    return {
        "status": "healthy",
        "app_name": config.value("general.application_name"),
        "app_env": settings.app_env,
        "llm_provider": config.llm_provider().name,
        "demo_mode": settings.demo_mode,
        "confidence_threshold": config.value("risk.medium_threshold"),
    }
