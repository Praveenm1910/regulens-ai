from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from ..models import AuditLog
from ..repositories import AuditRepository


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = AuditRepository(db)

    def log(
        self,
        *,
        user_id: int | None,
        entity_type: str,
        entity_id: str | int,
        action: str,
        previous: dict[str, Any] | None = None,
        new: dict[str, Any] | None = None,
        reason: str | None = None,
    ) -> AuditLog:
        from .configuration_service import ConfigurationService

        if ConfigurationService(self.db).value("audit.redact_payloads", False):
            previous, new = None, None
        entry = AuditLog(
            user_id=user_id,
            entity_type=entity_type,
            entity_id=str(entity_id),
            action=action,
            previous_value=previous,
            new_value=new,
            reason=reason,
        )
        return self.repository.create(entry)

    def list(self, filters: dict | None, page: int, page_size: int, sort_by: str | None, sort_order: str) -> tuple[list[dict], int]:
        from .configuration_service import ConfigurationService

        filters = dict(filters or {})
        if filters.get("date_from") is None:
            days = int(ConfigurationService(self.db).value("audit.retention_days", 365))
            filters["date_from"] = datetime.utcnow() - timedelta(days=days)
        return self.repository.list_enriched(
            filters, page=page, page_size=page_size, sort_by=sort_by, sort_order=sort_order
        )

    def get(self, log_id: int) -> AuditLog:
        return self.repository.get_or_fail(log_id)
