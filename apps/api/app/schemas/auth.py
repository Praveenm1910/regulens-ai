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
    email: str
    role: UserRole
    department: str | None = None
    is_active: bool
    created_at: datetime


TokenResponse.model_rebuild()
