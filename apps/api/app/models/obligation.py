from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base
from .enums import CitationStatus, ExtractionStatus, ReviewStatus
from .user import _enum


class Obligation(Base):
    __tablename__ = "obligations"
    __table_args__ = (
        Index("ix_obligations_clause", "clause_id"),
        Index("ix_obligations_review", "review_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    clause_id: Mapped[int] = mapped_column(ForeignKey("regulatory_clauses.id", ondelete="CASCADE"), nullable=False)
    obligation_text: Mapped[str] = mapped_column(Text, nullable=False)
    obligation_type: Mapped[str] = mapped_column(String(60), nullable=False, default="OTHER")
    responsible_role: Mapped[str] = mapped_column(String(120), nullable=False, default="Compliance Officer")
    explicit_deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    deadline_basis: Mapped[str | None] = mapped_column(Text, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    applicability_conditions: Mapped[list] = mapped_column(JSON(), default=list, nullable=False)
    required_evidence: Mapped[list] = mapped_column(JSON(), default=list, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    needs_officer_review: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    extraction_status: Mapped[ExtractionStatus] = mapped_column(
        _enum("extraction_status", ExtractionStatus), nullable=False, default=ExtractionStatus.EXTRACTED
    )
    citation_status: Mapped[CitationStatus] = mapped_column(
        _enum("citation_status", CitationStatus), nullable=False, default=CitationStatus.VERIFIED
    )
    review_status: Mapped[ReviewStatus] = mapped_column(
        _enum("review_status", ReviewStatus), nullable=False, default=ReviewStatus.PENDING
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, server_default=func.now(), nullable=False)

    clause: Mapped["RegulatoryClause"] = relationship(back_populates="obligations")
    findings: Mapped[list["Finding"]] = relationship(back_populates="obligation", cascade="all, delete-orphan")
