from __future__ import annotations

from ai_contracts import CitationContract
from sqlalchemy.orm import Session

from ..document_processing.text_cleaner import normalise_for_comparison
from ..models import RegulationDocument, RegulatoryClause


class CitationRetriever:
    """Builds citations only from persisted document/clause records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def build(self, clause_id: int, source_text: str | None = None) -> CitationContract | None:
        clause = self.db.get(RegulatoryClause, clause_id)
        if clause is None:
            return None
        document = self.db.get(RegulationDocument, clause.document_id)
        if document is None:
            return None
        return CitationContract(
            document_id=document.id,
            clause_id=clause.id,
            regulator=document.regulator,
            document_title=document.document_title,
            circular_number=document.circular_number,
            clause_number=clause.clause_number,
            page_number=clause.page_number,
            exact_source_text=source_text or clause.clause_text[:1500],
            source_url=document.source_url,
        )

    def verify(self, clause_id: int, source_text: str, document_id: int | None = None) -> tuple[bool, str]:
        """Verify that a citation points to an actual stored clause and quote."""
        clause = self.db.get(RegulatoryClause, clause_id)
        if clause is None:
            return False, "Referenced clause does not exist"
        if document_id is not None and clause.document_id != document_id:
            return False, "Referencing document does not own the cited clause"
        document = self.db.get(RegulationDocument, clause.document_id)
        if document is None:
            return False, "Cited document record does not exist"
        needle = normalise_for_comparison(source_text)
        haystack = normalise_for_comparison(clause.clause_text)
        if not needle or needle not in haystack:
            return False, "Source text does not appear verbatim in the stored clause"
        return True, "Citation verified against stored regulatory clause"
