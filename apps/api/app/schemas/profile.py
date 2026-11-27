from __future__ import annotations

import re
from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, EmailStr, Field, field_validator

from ..core.permissions import UserRole
from .common import ORMModel

_PHONE = re.compile(r"^\+?[0-9 ()-]{7,25}$")
_LANGUAGE = re.compile(r"^[a-z]{2,8}(?:-[A-Za-z0-9]{2,4})?$")
_AVATAR = re.compile(r"^(https?://\S+|data:image/(png|jpeg|jpg|gif|webp);base64,[A-Za-z0-9+/=]+)$")


class ProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    first_name: str | None = Field(default=None, max_length=80)
    last_name: str | None = Field(default=None, max_length=80)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=40)
    job_title: str | None = Field(default=None, max_length=120)
    department: str | None = Field(default=None, max_length=120)
    organization: str | None = Field(default=None, max_length=160)
    avatar_url: str | None = Field(default=None, max_length=1_000_000)
    timezone: str = Field(default="UTC", max_length=64)
    preferred_language: str = Field(default="en", max_length=32)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is not None and not _PHONE.fullmatch(value):
            raise ValueError("Phone number must contain 7-25 digits or phone characters")
        return value or None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except Exception as exc:
            raise ValueError("Timezone must be a valid IANA timezone") from exc
        return value

    @field_validator("preferred_language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        if not _LANGUAGE.fullmatch(value):
            raise ValueError("Preferred language must be a short locale code such as en or en-US")
        return value

    @field_validator("avatar_url")
    @classmethod
    def validate_avatar(cls, value: str | None) -> str | None:
        if value and not _AVATAR.fullmatch(value):
            raise ValueError("Avatar must be an http(s) URL or a base64 data:image value")
        return value or None


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


class UserRoleUpdate(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None
    reason: str | None = Field(default=None, max_length=500)


class UserOut(ORMModel):
    id: int
    name: str
    first_name: str | None = None
    last_name: str | None = None
    email: str
    phone: str | None = None
    job_title: str | None = None
    role: UserRole
    department: str | None = None
    organization: str | None = None
    avatar_url: str | None = None
    timezone: str = "UTC"
    preferred_language: str = "en"
    is_active: bool
    created_at: datetime
    updated_at: datetime | None = None


class MessageOut(BaseModel):
    message: str


class NotificationOut(ORMModel):
    id: int
    event: str
    channel: str
    title: str
    message: str
    is_read: bool
    created_at: datetime
