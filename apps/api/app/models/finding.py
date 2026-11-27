from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base
from .enums import CitationStatus, MappingStatus, ReviewStatus, Severity


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (
        Index("ix_findings_severity_review", "severity", "review_status"),
        Index("ix_findings_obligation", "obligation_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    obligation_id: Mapped[int] = mapped_column(ForeignKey("obligations.id", ondelete="CASCADE"), nullable=False)
    policy_id: Mapped[int | None] = mapped_column(ForeignKey("internal_policies.id", ondelete="SET NULL"), nullable=True)
    control_id: Mapped[int | None] = mapped_column(ForeignKey("controls.id", ondelete="SET NULL"), nullable=True)
    gap_description: Mapped[str] = mapped_column(Text, nullable=False)
    gap_type: Mapped[str] = mapped_column(String(60), nullable=False, default="OTHER")
    mapping_status: Mapped[MappingStatus] = mapped_column(
        Enum(MappingStatus, name="mapping_status", native_enum=False, values_callable=lambda e: [m.value for m in e], length=40),
        nullable=False,
        default=MappingStatus.NEEDS_REVIEW,
    )
    severity: Mapped[Severity] = mapped_column(
        Enum(Severity, name="severity", native_enum=False, values_callable=lambda e: [m.value for m in e], length=20),
        nullable=False,
        default=Severity.MEDIUM,
    )
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_status: Mapped[ReviewStatus] = mapped_column(
        Enum(ReviewStatus, name="review_status", native_enum=False, values_callable=lambda e: [m.value for m in e], length=40),
        nullable=False,
        default=ReviewStatus.PENDING,
    )
    target_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    citation_status: Mapped[CitationStatus] = mapped_column(
        Enum(CitationStatus, name="citation_status_finding", native_enum=False, values_callable=lambda e: [m.value for m in e], length=40),
        nullable=False,
        default=CitationStatus.VERIFIED,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, server_default=func.now(), nullable=False
    )

    obligation: Mapped["Obligation"] = relationship(back_populates="findings")
    policy: Mapped["Policy | None"] = relationship(back_populates="findings")
    control: Mapped["Control | None"] = relationship(back_populates="findings")
    action_items: Mapped[list["ActionItem"]] = relationship(back_populates="finding", cascade="all, delete-orphan")
    reviews: Mapped[list["Review"]] = relationship(back_populates="finding", cascade="all, delete-orphan", order_by="Review.id")
