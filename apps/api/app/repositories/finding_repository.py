from __future__ import annotations

from typing import Any

from sqlalchemy import func, select

from ..models import ActionItem, Control, Finding, Obligation, Policy, RegulationDocument, RegulatoryClause
from .base import BaseRepository


class FindingRepository(BaseRepository[Finding]):
    model = Finding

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
        due = (
            select(ActionItem.approved_due_date)
            .where(ActionItem.finding_id == Finding.id)
            .order_by(ActionItem.approved_due_date.asc().nulls_last())
            .limit(1)
            .scalar_subquery()
        )
        due = func.coalesce(Finding.target_due_date, due).label("due_date")
        query = (
            select(
                Finding,
                Obligation.obligation_text,
                RegulatoryClause.clause_number,
                RegulationDocument.regulator,
                RegulationDocument.document_title,
                Policy.policy_name,
                Control.control_name,
                due,
            )
            .join(Obligation, Finding.obligation_id == Obligation.id)
            .join(RegulatoryClause, Obligation.clause_id == RegulatoryClause.id)
            .join(RegulationDocument, RegulatoryClause.document_id == RegulationDocument.id)
            .outerjoin(Policy, Finding.policy_id == Policy.id)
            .outerjoin(Control, Finding.control_id == Control.id)
        )
        if filters.get("severity"):
            query = query.where(Finding.severity == filters["severity"])
        if filters.get("review_status"):
            query = query.where(Finding.review_status == filters["review_status"])
        if filters.get("mapping_status"):
            query = query.where(Finding.mapping_status == filters["mapping_status"])
        if filters.get("citation_status"):
            query = query.where(Finding.citation_status == filters["citation_status"])
        if filters.get("regulator"):
            query = query.where(RegulationDocument.regulator == filters["regulator"])
        if filters.get("min_confidence") is not None:
            query = query.where(Finding.confidence_score >= filters["min_confidence"])
        if filters.get("max_confidence") is not None:
            query = query.where(Finding.confidence_score <= filters["max_confidence"])
        if search:
            pattern = f"%{search}%"
            query = query.where(
                Finding.gap_description.ilike(pattern) | Obligation.obligation_text.ilike(pattern)
            )
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        sort_column = {
            "severity": Finding.severity,
            "review_status": Finding.review_status,
            "created_at": Finding.created_at,
            "confidence_score": Finding.confidence_score,
        }.get(sort_by or "created_at", Finding.created_at)
        query = query.order_by(sort_column.asc() if sort_order == "asc" else sort_column.desc())
        rows = self.db.execute(query.offset((page - 1) * page_size).limit(page_size)).all()
        return [self._enrich_row(row) for row in rows], int(total)

    def get_enriched(self, finding_id: int) -> dict | None:
        due = (
            select(ActionItem.approved_due_date)
            .where(ActionItem.finding_id == Finding.id)
            .limit(1)
            .scalar_subquery()
        )
        due = func.coalesce(Finding.target_due_date, due).label("due_date")
        query = (
            select(
                Finding,
                Obligation.obligation_text,
                RegulatoryClause.clause_number,
                RegulationDocument.regulator,
                RegulationDocument.document_title,
                Policy.policy_name,
                Control.control_name,
                due,
            )
            .join(Obligation, Finding.obligation_id == Obligation.id)
            .join(RegulatoryClause, Obligation.clause_id == RegulatoryClause.id)
            .join(RegulationDocument, RegulatoryClause.document_id == RegulationDocument.id)
            .outerjoin(Policy, Finding.policy_id == Policy.id)
            .outerjoin(Control, Finding.control_id == Control.id)
            .where(Finding.id == finding_id)
        )
        row = self.db.execute(query).first()
        return self._enrich_row(row) if row else None

    @staticmethod
    def _enrich_row(row) -> dict:
        return {
            **BaseRepository._row_dict(row.Finding),
            "obligation_text": row.obligation_text,
            "clause_number": row.clause_number,
            "regulator": row.regulator,
            "document_title": row.document_title,
            "policy_name": row.policy_name,
            "control_name": row.control_name,
            "due_date": row.due_date,
        }

    def list_for_document(self, document_id: int) -> list[Finding]:
        return list(
            self.db.scalars(
                select(Finding)
                .join(Obligation, Finding.obligation_id == Obligation.id)
                .join(RegulatoryClause, Obligation.clause_id == RegulatoryClause.id)
                .where(RegulatoryClause.document_id == document_id)
            ).all()
        )
