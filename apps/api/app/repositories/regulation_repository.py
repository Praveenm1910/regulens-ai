from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..models import RegulationDocument, RegulatoryClause
from .base import BaseRepository


class RegulationRepository(BaseRepository[RegulationDocument]):
    model = RegulationDocument

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def get_by_hash(self, document_hash: str) -> RegulationDocument | None:
        return self.db.scalar(select(RegulationDocument).where(RegulationDocument.document_hash == document_hash))

    def get_with_clauses(self, document_id: int) -> RegulationDocument | None:
        return self.db.scalar(
            select(RegulationDocument)
            .options(selectinload(RegulationDocument.clauses))
            .where(RegulationDocument.id == document_id)
        )

    def list_enriched(
        self,
        filters: dict[str, Any] | None = None,
        *,
        page: int = 1,
        page_size: int = 20,
        sort_by: str | None = None,
        sort_order: str = "desc",
        search: str | None = None,
    ) -> tuple[list[dict], int]:
        filters = filters or {}
        query = (
            select(
                RegulationDocument,
                func.count(RegulatoryClause.id).label("clause_count"),
            )
            .outerjoin(RegulatoryClause, RegulatoryClause.document_id == RegulationDocument.id)
            .group_by(RegulationDocument.id)
        )
        for key in ("regulator", "processing_status", "document_type"):
            if filters.get(key):
                query = query.where(getattr(RegulationDocument, key) == filters[key])
        if search:
            pattern = f"%{search}%"
            query = query.where(
                func.coalesce(RegulationDocument.document_title, "").ilike(pattern)
                | func.coalesce(RegulationDocument.circular_number, "").ilike(pattern)
            )
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        sort_column = getattr(RegulationDocument, sort_by or "created_at")
        query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())
        rows = self.db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
        return [
            {**self._row_dict(row.RegulationDocument), "clause_count": row.clause_count}
            for row in rows
        ], int(total)

    def list_clauses(self, document_id: int) -> list[RegulatoryClause]:
        return list(
            self.db.scalars(
                select(RegulatoryClause)
                .where(RegulatoryClause.document_id == document_id)
                .order_by(RegulatoryClause.clause_number)
            ).all()
        )

    def clause_for_document(self, document_id: int, clause_id: int) -> RegulatoryClause | None:
        return self.db.scalar(
            select(RegulatoryClause).where(
                RegulatoryClause.id == clause_id,
                RegulatoryClause.document_id == document_id,
            )
        )


class ClauseRepository(BaseRepository[RegulatoryClause]):
    model = RegulatoryClause
