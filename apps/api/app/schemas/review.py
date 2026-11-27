from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from .common import ORMModel


class ReviewRequest(BaseModel):
    comments: str | None = Field(default=None, max_length=4000)
    reason: str | None = Field(default=None, max_length=2000)
    severity: str | None = Field(default=None, pattern="^(CRITICAL|HIGH|MEDIUM|LOW)$")
    owner_id: int | None = None
    due_date: str | None = None
    gap_description: str | None = None
    policy_id: int | None = None
    control_id: int | None = None


class ReviewOut(ORMModel):
    id: int
    finding_id: int
    reviewer_id: int
    decision: str
    comments: str | None = None
    previous_values: dict | None = None
    updated_values: dict | None = None
    reviewed_at: datetime
    reviewer_name: str | None = None
