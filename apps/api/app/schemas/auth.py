from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from ..core.permissions import UserRole
from .common import ORMModel


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.VIEWER
    department: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserOut"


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


TokenResponse.model_rebuild()
