from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base
from .enums import ImplementationStatus


class Control(Base):
    __tablename__ = "controls"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    control_code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    control_name: Mapped[str] = mapped_column(String(250), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    implementation_status: Mapped[ImplementationStatus] = mapped_column(
        Enum(
            ImplementationStatus,
            name="implementation_status",
            native_enum=False,
            values_callable=lambda e: [m.value for m in e],
            length=40,
        ),
        nullable=False,
        default=ImplementationStatus.NOT_IMPLEMENTED,
    )
    evidence_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, server_default=func.now(), nullable=False)

    owner: Mapped["User | None"] = relationship(back_populates="owned_controls", foreign_keys=[owner_id])
    findings: Mapped[list["Finding"]] = relationship(back_populates="control")
