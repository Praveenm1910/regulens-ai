from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from .common import ORMModel


class PolicyCreate(BaseModel):
    policy_name: str = Field(min_length=2, max_length=250)
    policy_version: str = "1.0"
    policy_content: str = Field(min_length=10)
    department: str | None = None
    effective_date: date | None = None
    approval_status: str = "APPROVED"


class PolicyOut(ORMModel):
    id: int
    policy_name: str
    policy_version: str
    policy_content: str
    department: str | None = None
    effective_date: date | None = None
    approval_status: str
    source_path: str | None = None
    created_at: datetime


class PolicySectionOut(ORMModel):
    id: int
    policy_name: str
    section_title: str
    section_text: str
    relevance_score: float
