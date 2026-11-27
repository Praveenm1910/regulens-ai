from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.permissions import UserRole
from ..database.base import Base
from .enums import StrEnum


def _enum(column_name: str, enum_cls: type[StrEnum]) -> Enum:
    return Enum(enum_cls, name=column_name, native_enum=False, values_callable=lambda e: [m.value for m in e], length=40)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", native_enum=False, values_callable=lambda e: [m.value for m in e], length=40),
        nullable=False,
        default=UserRole.VIEWER,
    )
    department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, server_default=func.now(), nullable=False)

    owned_controls: Mapped[list["Control"]] = relationship(back_populates="owner", foreign_keys="Control.owner_id")
    assigned_actions: Mapped[list["ActionItem"]] = relationship(back_populates="owner", foreign_keys="ActionItem.assigned_owner_id")
    reviews: Mapped[list["Review"]] = relationship(back_populates="reviewer")
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")
