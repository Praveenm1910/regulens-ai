from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from .common import ORMModel


class ControlImportRow(BaseModel):
    control_code: str = Field(min_length=1, max_length=50)
    control_name: str = Field(min_length=1, max_length=250)
    description: str = ""
    department: str | None = None
    owner_email: str | None = None
    implementation_status: str = "NOT_IMPLEMENTED"
    evidence_reference: str | None = None


class ControlImportRequest(BaseModel):
    controls: list[ControlImportRow] = Field(min_length=1)


class ControlOut(ORMModel):
    id: int
    control_code: str
    control_name: str
    description: str
    department: str | None = None
    owner_id: int | None = None
    owner_name: str | None = None
    implementation_status: str
    evidence_reference: str | None = None
    created_at: datetime
