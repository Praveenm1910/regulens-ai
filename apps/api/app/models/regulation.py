from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base
from .enums import ProcessingStatus
from .user import _enum


class RegulationDocument(Base):
    __tablename__ = "regulatory_documents"
    __table_args__ = (Index("ix_regulations_regulator_status", "regulator", "processing_status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    regulator: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    document_title: Mapped[str] = mapped_column(String(500), nullable=False)
    circular_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    document_type: Mapped[str] = mapped_column(String(80), nullable=False, default="CIRCULAR")
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    document_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    processing_status: Mapped[ProcessingStatus] = mapped_column(
        _enum("processing_status", ProcessingStatus), nullable=False, default=ProcessingStatus.UPLOADED
    )
    extraction_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, server_default=func.now(), nullable=False)

    clauses: Mapped[list["RegulatoryClause"]] = relationship(
        back_populates="document", cascade="all, delete-orphan", order_by="RegulatoryClause.id"
    )


class RegulatoryClause(Base):
    __tablename__ = "regulatory_clauses"
    __table_args__ = (Index("ix_clauses_document_number", "document_id", "clause_number", unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("regulatory_documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    clause_number: Mapped[str] = mapped_column(String(80), nullable=False)
    page_number: Mapped[int | None] = mapped_column(nullable=True)
    clause_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_start_offset: Mapped[int] = mapped_column(default=0, nullable=False)
    source_end_offset: Mapped[int] = mapped_column(default=0, nullable=False)

    document: Mapped["RegulationDocument"] = relationship(back_populates="clauses")
    obligations: Mapped[list["Obligation"]] = relationship(back_populates="clause", cascade="all, delete-orphan")
