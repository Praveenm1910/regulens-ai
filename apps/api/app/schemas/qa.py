from __future__ import annotations

from pydantic import BaseModel, Field

from .common import ORMModel


class QARequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class QAResponse(ORMModel):
    answer: str
    citations: list[str]
    insufficient_evidence: bool
    disclaimer: str
