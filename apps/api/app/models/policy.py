from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base
from .enums import ApprovalStatus


class Policy(Base):
    __tablename__ = "internal_policies"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    policy_name: Mapped[str] = mapped_column(String(250), nullable=False, index=True)
    policy_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0")
    policy_content: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        Enum(ApprovalStatus, name="approval_status", native_enum=False, values_callable=lambda e: [m.value for m in e], length=30),
        nullable=False,
        default=ApprovalStatus.DRAFT,
    )
    source_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, server_default=func.now(), nullable=False)

    findings: Mapped[list["Finding"]] = relationship(back_populates="policy")
