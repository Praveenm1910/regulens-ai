from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Obligation
from ..retrieval import CitationRetriever


class CitationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.retriever = CitationRetriever(db)

    def for_obligation(self, obligation: Obligation) -> dict:
        citation = self.retriever.build(obligation.clause_id, obligation.obligation_text[:1500])
        if citation is None:
            return {"verified": False, "exact_source_text": "", "document_id": None, "clause_id": obligation.clause_id}
        data = citation.model_dump(mode="json")
        data["verified"] = obligation.citation_status == "VERIFIED"
        return data

    def verify_obligation(self, obligation: Obligation) -> tuple[bool, str]:
        verified, reason = self.retriever.verify(
            obligation.clause_id,
            obligation.obligation_text,
            obligation.clause.document_id if obligation.clause else None,
        )
        obligation.citation_status = "VERIFIED" if verified else "CITATION_UNVERIFIED"
        return verified, reason
