from __future__ import annotations

from datetime import date, datetime

from .common import ORMModel


class ObligationOut(ORMModel):
    id: int
    clause_id: int
    obligation_text: str
    obligation_type: str
    responsible_role: str
    explicit_deadline: date | None = None
    deadline_basis: str | None = None
    effective_date: date | None = None
    applicability_conditions: list = []
    required_evidence: list = []
    confidence_score: float
    explanation: str | None = None
    needs_officer_review: bool
    extraction_status: str
    citation_status: str
    review_status: str
    created_at: datetime
    clause_number: str | None = None
    document_id: int | None = None
    document_title: str | None = None
    regulator: str | None = None


class CitationOut(ORMModel):
    document_id: int
    clause_id: int
    regulator: str
    document_title: str
    circular_number: str | None = None
    clause_number: str
    page_number: int | None = None
    exact_source_text: str
    source_url: str | None = None
    verified: bool = True
