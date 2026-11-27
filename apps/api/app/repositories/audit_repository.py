from __future__ import annotations

from typing import Any

from sqlalchemy import func, select

from ..models import AuditLog, User
from .base import BaseRepository


class AuditRepository(BaseRepository[AuditLog]):
    model = AuditLog

    def list_enriched(
        self,
        filters: dict[str, Any] | None = None,
        *,
        page: int = 1,
        page_size: int = 20,
        sort_by: str | None = None,
        sort_order: str = "desc",
    ) -> tuple[list[dict], int]:
        filters = filters or {}
        query = select(AuditLog, User.name.label("user_name")).outerjoin(User, AuditLog.user_id == User.id)
        for key in ("entity_type", "entity_id", "action", "user_id"):
            if filters.get(key) is not None:
                query = query.where(getattr(AuditLog, key) == filters[key])
        if filters.get("date_from"):
            query = query.where(AuditLog.timestamp >= filters["date_from"])
        if filters.get("date_to"):
            query = query.where(AuditLog.timestamp <= filters["date_to"])
        if filters.get("search"):
            query = query.where(AuditLog.action.ilike(f"%{filters['search']}%"))
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        sort_column = (
            getattr(AuditLog, sort_by)
            if sort_by and sort_by in AuditLog.__table__.columns.keys()
            else AuditLog.timestamp
        )
        query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())
        rows = self.db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
        return [
            {**self._row_dict(row.AuditLog), "user_name": row.user_name}
            for row in rows
        ], int(total)
