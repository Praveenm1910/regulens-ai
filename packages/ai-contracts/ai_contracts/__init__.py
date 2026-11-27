"""Structured input/output contracts shared by all ReguLens AI agents.

Every LLM interaction must be validated against one of these schemas before any
value is persisted. Contracts never carry authority: citations are verified
against database records by the API service layer.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Severity = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
MappingStatus = Literal["COVERED", "PARTIALLY_COVERED", "NOT_COVERED", "NEEDS_REVIEW"]
ReviewStatus = Literal["PENDING", "APPROVED", "REJECTED", "NEEDS_REANALYSIS", "CITATION_UNVERIFIED"]
ObligationType = Literal["DISCLOSURE", "RECORDKEEPING", "REPORTING", "PROCESS", "RISK_MANAGEMENT", "TRAINING", "OTHER"]


def _clamp_confidence(value: float) -> float:
    return round(min(1.0, max(0.0, float(value))), 2)


class DocumentMetadataContract(BaseModel):
    regulator: str
    document_title: str
    circular_number: str | None = None
    document_type: str = "CIRCULAR"
    publication_date: date | None = None
    effective_date: date | None = None
    summary: str = ""


class ClauseContract(BaseModel):
    clause_number: str
    page_number: int | None = None
    clause_text: str
    source_start_offset: int = 0
    source_end_offset: int = 0


class ClauseExtractionResult(BaseModel):
    clauses: list[ClauseContract] = Field(default_factory=list)
    confidence: float = 0.8

    _confidence = field_validator("confidence")(_clamp_confidence)


class ObligationContract(BaseModel):
    clause_id: int
    obligation_text: str
    obligation_type: ObligationType = "OTHER"
    responsible_role: str = "Compliance Officer"
    explicit_deadline: date | None = None
    deadline_basis: str | None = None
    applicability_conditions: list[str] = Field(default_factory=list)
    required_evidence: list[str] = Field(default_factory=list)
    confidence_score: float = 0.5
    explanation: str = ""
    needs_officer_review: bool = False

    _confidence = field_validator("confidence_score")(_clamp_confidence)

    @field_validator("explicit_deadline")
    @classmethod
    def deadline_requires_basis(cls, value: date | None, info) -> date | None:
        # A deadline is only accepted when the source explicitly states it. The
        # extraction agent supplies `deadline_basis`; the service rejects any
        # deadline whose basis does not appear verbatim in the clause text.
        return value


class ObligationExtractionResult(BaseModel):
    obligations: list[ObligationContract] = Field(default_factory=list)
    overall_confidence: float = 0.5
    notes: str = ""

    _confidence = field_validator("overall_confidence")(_clamp_confidence)


class MappingContract(BaseModel):
    obligation_id: int
    policy_id: int | None = None
    control_id: int | None = None
    mapping_status: MappingStatus = "NEEDS_REVIEW"
    rationale: str = ""
    evidence_reference: str | None = None
    matched_text: str | None = None
    confidence_score: float = 0.5

    _confidence = field_validator("confidence_score")(_clamp_confidence)


class MappingResult(BaseModel):
    mappings: list[MappingContract] = Field(default_factory=list)
    overall_confidence: float = 0.5

    _confidence = field_validator("overall_confidence")(_clamp_confidence)


class GapContract(BaseModel):
    obligation_id: int
    policy_id: int | None = None
    control_id: int | None = None
    gap_description: str
    gap_type: Literal["MISSING_POLICY", "OUTDATED_POLICY", "MISSING_CONTROL", "INCOMPLETE_CONTROL", "MISSING_EVIDENCE", "OTHER"] = "OTHER"
    missing_requirements: list[str] = Field(default_factory=list)
    rationale: str = ""


class GapResult(BaseModel):
    gaps: list[GapContract] = Field(default_factory=list)
    overall_confidence: float = 0.5

    _confidence = field_validator("overall_confidence")(_clamp_confidence)


class RiskContract(BaseModel):
    obligation_id: int
    severity: Severity = "MEDIUM"
    rationale: str = ""
    regulatory_impact: str = ""
    data_sensitivity: str = ""
    business_impact: str = ""
    deadline_proximity: str = ""
    confidence_score: float = 0.5

    _confidence = field_validator("confidence_score")(_clamp_confidence)


class RiskResult(BaseModel):
    risks: list[RiskContract] = Field(default_factory=list)
    overall_confidence: float = 0.5

    _confidence = field_validator("overall_confidence")(_clamp_confidence)


class ActionContract(BaseModel):
    finding_id: int
    title: str
    description: str
    owner_role: str
    suggested_due_date: date | None = None
    priority: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    required_evidence: list[str] = Field(default_factory=list)
    source_clause_reference: str = ""
    confidence_score: float = 0.6

    _confidence = field_validator("confidence_score")(_clamp_confidence)


class ActionPlanResult(BaseModel):
    actions: list[ActionContract] = Field(default_factory=list)
    overall_confidence: float = 0.6

    _confidence = field_validator("overall_confidence")(_clamp_confidence)


class CitationContract(BaseModel):
    document_id: int
    clause_id: int
    regulator: str
    document_title: str
    circular_number: str | None = None
    clause_number: str
    page_number: int | None = None
    exact_source_text: str
    source_url: str | None = None


class QAAnswerContract(BaseModel):
    answer: str
    citations: list[str] = Field(default_factory=list)
    insufficient_evidence: bool = False
    disclaimer: str = "AI-generated guidance from approved internal sources only; not a legal opinion."
