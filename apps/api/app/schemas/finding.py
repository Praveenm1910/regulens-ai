from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from .common import ORMModel


class FindingOut(ORMModel):
    id: int
    obligation_id: int
    policy_id: int | None = None
    control_id: int | None = None
    gap_description: str
    gap_type: str
    mapping_status: str
    severity: str
    confidence_score: float
    rationale: str | None = None
    review_status: str
    citation_status: str
    target_due_date: date | None = None
    created_at: datetime
    updated_at: datetime | None = None
    obligation_text: str | None = None
    clause_number: str | None = None
    regulator: str | None = None
    document_title: str | None = None
    policy_name: str | None = None
    control_name: str | None = None
    due_date: date | None = None


class FindingPatch(BaseModel):
    severity: str | None = Field(default=None, pattern="^(CRITICAL|HIGH|MEDIUM|LOW)$")
    gap_description: str | None = None
    rationale: str | None = None
    policy_id: int | None = None
    control_id: int | None = None
    review_status: str | None = None
    due_date: date | None = None
    reason: str | None = None


class AnalyzeRequest(BaseModel):
    obligation_ids: list[int] | None = None
    document_id: int | None = None
    create_actions: bool = True


class FindingDetail(FindingOut):
    citations: list[dict] = []
    reviews: list[dict] = []
    actions: list[dict] = []
