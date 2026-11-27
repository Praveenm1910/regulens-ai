from __future__ import annotations

from typing import Any

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import ActionItem, Finding, User
from .base import BaseRepository


class ActionRepository(BaseRepository[ActionItem]):
    model = ActionItem

    _select_columns = (
        ActionItem,
        User.name.label("owner_name"),
        Finding.severity,
        Finding.gap_description,
    )

    def _base_query(self):
        return (
            select(*self._select_columns)
            .outerjoin(User, ActionItem.assigned_owner_id == User.id)
            .join(Finding, ActionItem.finding_id == Finding.id)
        )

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
        query = self._base_query()
        for key in ("status", "priority", "assigned_owner_id", "finding_id"):
            if filters.get(key) is not None:
                query = query.where(getattr(ActionItem, key) == filters[key])
        if filters.get("overdue"):
            query = query.where(ActionItem.approved_due_date < date.today())
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        allowed = {"approved_due_date", "priority", "status", "created_at", "id"}
        sort_column = getattr(ActionItem, sort_by) if sort_by in allowed else ActionItem.created_at
        query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())
        rows = self.db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
        return [
            {
                **row.ActionItem.__dict__,
                "assigned_owner_name": row.owner_name,
                "severity": row.severity,
                "finding_gap": row.gap_description,
            }
            for row in rows
        ], int(total)

    def get_enriched(self, action_id: int) -> dict | None:
        row = self.db.execute(self._base_query().where(ActionItem.id == action_id)).first()
        if row is None:
            return None
        return {
            **row.ActionItem.__dict__,
            "assigned_owner_name": row.owner_name,
            "severity": row.severity,
            "finding_gap": row.gap_description,
        }

    def list_for_finding(self, finding_id: int) -> list[ActionItem]:
        return list(
            self.db.scalars(select(ActionItem).where(ActionItem.finding_id == finding_id)).all()
        )

    def count_overdue(self) -> int:
        return int(
            self.db.scalar(
                select(func.count(ActionItem.id)).where(
                    ActionItem.approved_due_date < date.today(),
                    ActionItem.status.notin_(["COMPLETED", "REJECTED"]),
                )
            )
            or 0
        )
