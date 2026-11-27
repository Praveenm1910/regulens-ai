from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Obligation, RegulationDocument, RegulatoryClause
from .base import BaseRepository

OBLIGATION_JOIN_FIELDS = (
    RegulatoryClause.clause_number,
    RegulationDocument.id.label("document_id"),
    RegulationDocument.document_title,
    RegulationDocument.regulator,
)


class ObligationRepository(BaseRepository[Obligation]):
    model = Obligation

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
            select(Obligation, *OBLIGATION_JOIN_FIELDS)
            .join(RegulatoryClause, Obligation.clause_id == RegulatoryClause.id)
            .join(RegulationDocument, RegulatoryClause.document_id == RegulationDocument.id)
        )
        if filters.get("regulator"):
            query = query.where(RegulationDocument.regulator == filters["regulator"])
        if filters.get("department"):
            query = query.where(Obligation.responsible_role.ilike(f"%{filters['department']}%"))
        for key in ("review_status", "citation_status", "extraction_status"):
            if filters.get(key):
                query = query.where(getattr(Obligation, key) == filters[key])
        if filters.get("min_confidence") is not None:
            query = query.where(Obligation.confidence_score >= filters["min_confidence"])
        if search:
            query = query.where(Obligation.obligation_text.ilike(f"%{search}%"))
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        if sort_by == "regulator":
            sort_column = RegulationDocument.regulator
        elif sort_by == "clause_number":
            sort_column = RegulatoryClause.clause_number
        else:
            sort_column = getattr(Obligation, sort_by or "id")
        query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())
        rows = self.db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
        return [
            {
                **row.Obligation.__dict__,
                "clause_number": row.clause_number,
                "document_id": row.document_id,
                "document_title": row.document_title,
                "regulator": row.regulator,
            }
            for row in rows
        ], int(total)

    def get_enriched(self, obligation_id: int) -> dict | None:
        query = (
            select(Obligation, *OBLIGATION_JOIN_FIELDS)
            .join(RegulatoryClause, Obligation.clause_id == RegulatoryClause.id)
            .join(RegulationDocument, RegulatoryClause.document_id == RegulationDocument.id)
            .where(Obligation.id == obligation_id)
        )
        row = self.db.execute(query).first()
        if row is None:
            return None
        return {
            **row.Obligation.__dict__,
            "clause_number": row.clause_number,
            "document_id": row.document_id,
            "document_title": row.document_title,
            "regulator": row.regulator,
        }

    def find_by_clause(self, clause_id: int) -> list[Obligation]:
        return list(self.db.scalars(select(Obligation).where(Obligation.clause_id == clause_id)).all())

    def list_for_document(self, document_id: int) -> list[Obligation]:
        return list(
            self.db.scalars(
                select(Obligation)
                .join(RegulatoryClause, Obligation.clause_id == RegulatoryClause.id)
                .where(RegulatoryClause.document_id == document_id)
            ).all()
        )
