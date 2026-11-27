from __future__ import annotations

from datetime import date, datetime

from .common import ORMModel


class DashboardSummary(ORMModel):
    total_documents: int
    total_obligations: int
    open_findings: int
    critical_findings: int
    pending_approvals: int
    overdue_action_items: int
    covered_obligations: int
    partially_covered_obligations: int
    uncovered_obligations: int
    average_confidence: float


class SeverityDistribution(ORMModel):
    severity: str
    count: int


class ComplianceDistribution(ORMModel):
    status: str
    count: int


class RegulatorSummary(ORMModel):
    regulator: str
    documents: int
    obligations: int
    findings: int


class DeadlineItem(ORMModel):
    id: int
    title: str
    due_date: date
    kind: str
    severity: str | None = None
    status: str


class ActivityItem(ORMModel):
    id: int
    action: str
    entity_type: str
    entity_id: str
    user_name: str | None = None
    reason: str | None = None
    timestamp: datetime


class ReviewQueueItem(ORMModel):
    id: int
    obligation_text: str
    severity: str
    confidence_score: float
    citation_status: str
    created_at: datetime
    regulator: str | None = None
    gap_description: str | None = None
