from __future__ import annotations

from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from ..core.exceptions import NotFoundError

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Generic ORM persistence layer. All database access lives in repositories."""

    model: type[ModelT]

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _row_dict(entity: Any) -> dict[str, Any]:
        """Return a JSON-safe projection of an ORM row.

        SQLAlchemy stores instrumentation on ``_sa_instance_state``; it must not
        be exposed to API schemas, especially ``list[dict]`` fields.
        """
        return {key: value for key, value in entity.__dict__.items() if key != "_sa_instance_state"}

    def get(self, entity_id: int) -> ModelT | None:
        return self.db.get(self.model, entity_id)

    def get_or_fail(self, entity_id: int) -> ModelT:
        entity = self.get(entity_id)
        if entity is None:
            raise NotFoundError(f"{self.model.__name__} {entity_id} was not found")
        return entity

    def list(
        self,
        filters: dict[str, Any] | None = None,
        *,
        page: int = 1,
        page_size: int = 20,
        sort_by: str | None = None,
        sort_order: str = "desc",
    ) -> tuple[list[ModelT], int]:
        query = select(self.model)
        query = self._apply_filters(query, filters or {})
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        query = self._apply_sort(query, sort_by, sort_order)
        query = query.offset((page - 1) * page_size).limit(page_size)
        return list(self.db.scalars(query).unique().all()), int(total)

    def create(self, entity: ModelT) -> ModelT:
        self.db.add(entity)
        self.db.flush()
        return entity

    def update(self, entity: ModelT, values: dict[str, Any]) -> ModelT:
        for key, value in values.items():
            if hasattr(entity, key):
                setattr(entity, key, value)
        self.db.flush()
        return entity

    def delete(self, entity: ModelT) -> None:
        self.db.delete(entity)
        self.db.flush()

    def _apply_filters(self, query: Select, filters: dict[str, Any]) -> Select:
        for key, value in filters.items():
            if value is None or not hasattr(self.model, key):
                continue
            column = getattr(self.model, key)
            if isinstance(value, (list, tuple, set)):
                query = query.where(column.in_(value))
            elif isinstance(value, str) and "%" in value:
                query = query.where(column.like(value))
            else:
                query = query.where(column == value)
        return query

    def _apply_sort(self, query: Select, sort_by: str | None, sort_order: str) -> Select:
        if not sort_by or sort_by not in self.model.__table__.columns.keys():
            sort_by = "id"
        column = getattr(self.model, sort_by)
        return query.order_by(column.asc() if sort_order == "asc" else column.desc())
