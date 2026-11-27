from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class IngestionInput(BaseModel):
    file_path: str
    filename: str
    content_type: str
    regulator: str
    document_title: str | None = None
    circular_number: str | None = None
    document_type: str = "CIRCULAR"
    source_url: str | None = None
    publication_date: date | None = None
    effective_date: date | None = None


class ClauseExtractionInput(BaseModel):
    text: str
    page_starts: list[tuple[int, int]] = Field(default_factory=list)


class ClausePayload(BaseModel):
    id: int
    clause_number: str
    clause_text: str
    page_number: int | None = None


class ObligationExtractionInput(BaseModel):
    document_id: int
    regulator: str
    document_title: str
    clauses: list[ClausePayload]


class MappingInput(BaseModel):
    obligations: list[dict]
    policies: list[dict]
    controls: list[dict]


class GapAnalysisInput(BaseModel):
    obligations: list[dict]
    mappings: list[dict]


class RiskAssessmentInput(BaseModel):
    obligations: list[dict]
    gaps: list[dict]


class ActionPlanInput(BaseModel):
    findings: list[dict]


class QAInput(BaseModel):
    question: str
    sources: list[dict]
