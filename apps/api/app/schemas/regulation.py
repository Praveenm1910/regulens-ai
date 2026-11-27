from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field, HttpUrl

from .common import ORMModel


class RegulationOut(ORMModel):
    id: int
    regulator: str
    document_title: str
    circular_number: str | None = None
    document_type: str
    publication_date: date | None = None
    effective_date: date | None = None
    source_url: str | None = None
    processing_status: str
    extraction_error: str | None = None
    created_at: datetime
    clause_count: int = 0


class ClauseOut(ORMModel):
    id: int
    document_id: int
    clause_number: str
    page_number: int | None = None
    clause_text: str
    source_start_offset: int
    source_end_offset: int


class UrlIngestRequest(BaseModel):
    url: HttpUrl
    regulator: str = Field(min_length=2, max_length=80)
    document_title: str | None = Field(default=None, max_length=500)
    circular_number: str | None = None
    document_type: str = "CIRCULAR"


class UploadMetadata(BaseModel):
    regulator: str = Field(min_length=2, max_length=80)
    document_title: str | None = Field(default=None, max_length=500)
    circular_number: str | None = None
    document_type: str = "CIRCULAR"
    publication_date: date | None = None
    effective_date: date | None = None
    source_url: str | None = None


class ExtractionResult(BaseModel):
    document_id: int
    clauses_created: int
    obligations_created: int
    processing_status: str
    message: str
