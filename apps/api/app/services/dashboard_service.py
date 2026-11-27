from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import (
    ActionItem,
    Finding,
    Obligation,
    RegulationDocument,
    RegulatoryClause,
)
from ..repositories import ActionRepository, AuditRepository
from .configuration_service import ConfigurationService


class DashboardService:
    """All values are aggregated from persisted records; no frontend constants."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.actions = ActionRepository(db)
        self.audit = AuditRepository(db)
        self.config = ConfigurationService(db)

    def summary(self) -> dict:
        def count(model, condition=None) -> int:
            query = select(func.count()).select_from(model)
            if condition is not None:
                query = query.where(condition)
            return int(self.db.scalar(query) or 0)

        findings_open = Finding.review_status.notin_(["APPROVED", "REJECTED"])
        avg = self.db.scalar(select(func.avg(Obligation.confidence_score))) or 0.0
        return {
            "total_documents": count(RegulationDocument),
            "total_obligations": count(Obligation),
            "open_findings": count(Finding, findings_open),
            "critical_findings": count(Finding, Finding.severity == "CRITICAL"),
            "pending_approvals": count(Finding, Finding.review_status == "PENDING"),
            "overdue_action_items": self.actions.count_overdue(),
            "covered_obligations": count(Finding, Finding.mapping_status == "COVERED"),
            "partially_covered_obligations": count(Finding, Finding.mapping_status == "PARTIALLY_COVERED"),
            "uncovered_obligations": count(Finding, Finding.mapping_status == "NOT_COVERED"),
            "average_confidence": round(float(avg), 2),
        }

    def severity_distribution(self) -> list[dict]:
        rows = self.db.execute(
            select(Finding.severity, func.count(Finding.id)).group_by(Finding.severity)
        ).all()
        return [{"severity": str(row[0]), "count": int(row[1])} for row in rows]

    def compliance_distribution(self) -> list[dict]:
        rows = self.db.execute(
            select(Finding.mapping_status, func.count(Finding.id)).group_by(Finding.mapping_status)
        ).all()
        return [{"status": str(row[0]), "count": int(row[1])} for row in rows]

    def regulator_summary(self) -> list[dict]:
        rows = self.db.execute(
            select(
                RegulationDocument.regulator,
                func.count(func.distinct(RegulationDocument.id)).label("documents"),
                func.count(func.distinct(Obligation.id)).label("obligations"),
                func.count(func.distinct(Finding.id)).label("findings"),
            )
            .outerjoin(RegulatoryClause, RegulatoryClause.document_id == RegulationDocument.id)
            .outerjoin(Obligation, Obligation.clause_id == RegulatoryClause.id)
            .outerjoin(Finding, Finding.obligation_id == Obligation.id)
            .group_by(RegulationDocument.regulator)
            .order_by(RegulationDocument.regulator)
        ).all()
        return [
            {"regulator": row[0], "documents": int(row[1]), "obligations": int(row[2]), "findings": int(row[3])}
            for row in rows
        ]

    def upcoming_deadlines(self, days: int = 90) -> list[dict]:
        today = date.today()
        end = today + timedelta(days=days)
        items: list[dict] = []
        obligations = self.db.execute(
            select(Obligation.id, Obligation.obligation_text, Obligation.explicit_deadline)
            .where(Obligation.explicit_deadline >= today, Obligation.explicit_deadline <= end)
        ).all()
        for row in obligations:
            items.append(
                {
                    "id": row[0],
                    "title": row[1][:120],
                    "due_date": row[2],
                    "kind": "OBLIGATION",
                    "severity": None,
                    "status": "PENDING",
                }
            )
        actions = self.db.execute(
            select(
                ActionItem.id,
                ActionItem.task_description,
                ActionItem.approved_due_date,
                ActionItem.priority,
                ActionItem.status,
            ).where(ActionItem.approved_due_date >= today, ActionItem.approved_due_date <= end)
        ).all()
        for row in actions:
            items.append(
                {
                    "id": row[0],
                    "title": row[1][:120],
                    "due_date": row[2],
                    "kind": "ACTION",
                    "severity": str(row[3]),
                    "status": str(row[4]),
                }
            )
        items.sort(key=lambda item: item["due_date"])
        return items[:20]

    def recent_activity(self, limit: int = 10) -> list[dict]:
        rows, _ = self.audit.list_enriched({}, page=1, page_size=limit, sort_by="timestamp", sort_order="desc")
        return [
            {
                "id": row["id"],
                "action": row["action"],
                "entity_type": row["entity_type"],
                "entity_id": row["entity_id"],
                "user_name": row.get("user_name"),
                "reason": row.get("reason"),
                "timestamp": row["timestamp"],
            }
            for row in rows
        ]

    def review_queue(self, limit: int | None = None) -> list[dict]:
        limit = limit if limit is not None else int(self.config.value("review.max_items", 10))
        statuses = ["PENDING", "NEEDS_REANALYSIS"]
        if self.config.value("review.include_unverified", True):
            statuses.append("CITATION_UNVERIFIED")
        rows = self.db.execute(
            select(
                Finding.id,
                Finding.gap_description,
                Finding.severity,
                Finding.confidence_score,
                Finding.citation_status,
                Finding.created_at,
                RegulationDocument.regulator,
            )
            .join(Obligation, Finding.obligation_id == Obligation.id)
            .join(RegulatoryClause, Obligation.clause_id == RegulatoryClause.id)
            .join(RegulationDocument, RegulatoryClause.document_id == RegulationDocument.id)
            .where(Finding.review_status.in_(statuses))
            .order_by(Finding.created_at.desc())
            .limit(limit)
        ).all()
        return [
            {
                "id": row[0],
                "obligation_text": row[1][:140],
                "severity": str(row[2]),
                "confidence_score": float(row[3]),
                "citation_status": str(row[4]),
                "created_at": row[5],
                "regulator": row[6],
                "gap_description": row[1],
            }
            for row in rows
        ]
