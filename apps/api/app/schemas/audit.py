from __future__ import annotations

from datetime import datetime

from .common import ORMModel


class AuditLogOut(ORMModel):
    id: int
    user_id: int | None = None
    user_name: str | None = None
    entity_type: str
    entity_id: str
    action: str
    previous_value: dict | None = None
    new_value: dict | None = None
    reason: str | None = None
    timestamp: datetime
