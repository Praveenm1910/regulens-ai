from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from .common import ORMModel


class SettingOptionOut(BaseModel):
    label: str
    value: Any


class SettingEntryOut(ORMModel):
    section: str
    key: str
    label: str
    description: str
    type: str
    value: Any
    default_value: Any
    options: list[SettingOptionOut] = Field(default_factory=list)
    min: float | None = None
    max: float | None = None
    step: float | None = None
    pattern: str | None = None
    sensitive: bool
    masked: bool
    configured: bool
    requires_confirmation: bool
    resettable: bool
    version: int
    updated_at: datetime | None = None
    updated_by: str | None = None


class SettingsSectionOut(BaseModel):
    id: str
    label: str
    description: str
    entries: list[SettingEntryOut]


class AdminSettingsOut(BaseModel):
    sections: list[SettingsSectionOut]
    generated_at: datetime


class SettingUpdate(BaseModel):
    value: Any


class SettingValidationOut(BaseModel):
    section: str
    key: str
    valid: bool
    message: str | None = None
    normalized_value: Any = None


class SettingHistoryOut(ORMModel):
    id: int
    section: str
    key: str
    version: int
    old_value: Any
    new_value: Any
    changed_by: str | None = None
    reason: str | None = None
    created_at: datetime


class SettingVersionOut(ORMModel):
    section: str
    key: str
    version: int
    updated_at: datetime | None = None
    updated_by: str | None = None


class SettingReset(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class SettingUpdateRequest(BaseModel):
    value: Any
    reason: str | None = Field(default=None, max_length=500)
