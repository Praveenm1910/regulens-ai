from __future__ import annotations

from sqlalchemy.orm import Session

from ..core.exceptions import NotFoundError
from ..models import User
from ..repositories import ObligationRepository
from .citation_service import CitationService


class ObligationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = ObligationRepository(db)
        self.citations = CitationService(db)

    def list(
        self,
        filters: dict | None,
        page: int,
        page_size: int,
        sort_by: str | None,
        sort_order: str,
        search: str | None,
    ) -> tuple[list[dict], int]:
        return self.repository.list_enriched(
            filters,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
            search=search,
        )

    def get(self, obligation_id: int) -> dict:
        data = self.repository.get_enriched(obligation_id)
        if data is None:
            raise NotFoundError(f"Obligation {obligation_id} was not found")
        return data

    def citations(self, obligation_id: int) -> list[dict]:
        obligation = self.repository.get_or_fail(obligation_id)
        return [self.citations.for_obligation(obligation)]

    def for_document(self, document_id: int) -> list:
        return self.repository.list_for_document(document_id)
