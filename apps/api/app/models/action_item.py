from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base
from .enums import ActionStatus, Severity


class ActionItem(Base):
    __tablename__ = "action_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str | None] = mapped_column(String(250), nullable=True)
    assigned_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    suggested_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    approved_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    priority: Mapped[Severity] = mapped_column(
        Enum(Severity, name="action_priority", native_enum=False, values_callable=lambda e: [m.value for m in e], length=20),
        nullable=False,
        default=Severity.MEDIUM,
    )
    required_evidence: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source_clause_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ActionStatus] = mapped_column(
        Enum(ActionStatus, name="action_status", native_enum=False, values_callable=lambda e: [m.value for m in e], length=30),
        nullable=False,
        default=ActionStatus.PENDING_APPROVAL,
    )
    completion_evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, server_default=func.now(), nullable=False)

    finding: Mapped["Finding"] = relationship(back_populates="action_items")
    owner: Mapped["User | None"] = relationship(back_populates="assigned_actions", foreign_keys=[assigned_owner_id])
