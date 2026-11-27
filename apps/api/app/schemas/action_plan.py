from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from .common import ORMModel


class ActionOut(ORMModel):
    id: int
    finding_id: int
    title: str | None = None
    task_description: str
    assigned_owner_id: int | None = None
    assigned_owner_name: str | None = None
    suggested_due_date: date | None = None
    approved_due_date: date | None = None
    priority: str
    required_evidence: list = []
    source_clause_reference: str | None = None
    status: str
    completion_evidence: str | None = None
    created_at: datetime
    severity: str | None = None
    finding_gap: str | None = None


class ActionPatch(BaseModel):
    task_description: str | None = None
    assigned_owner_id: int | None = None
    approved_due_date: date | None = None
    suggested_due_date: date | None = None
    priority: str | None = Field(default=None, pattern="^(CRITICAL|HIGH|MEDIUM|LOW)$")
    status: str | None = Field(default=None, pattern="^(DRAFT|PENDING_APPROVAL|APPROVED|IN_PROGRESS|COMPLETED|REJECTED)$")
    completion_evidence: str | None = None
    reason: str | None = None


class GenerateActionsRequest(BaseModel):
    finding_ids: list[int] | None = None
    document_id: int | None = None
