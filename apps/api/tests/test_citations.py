from __future__ import annotations

from app.models import Finding, Obligation
from app.models.enums import CitationStatus, ReviewStatus
from app.services.citation_service import CitationService
from app.services.finding_service import FindingService


def test_citation_verifier_checks_verbatim_source(db, sample_document):
    obligation = db.query(Obligation).one()
    service = CitationService(db)

    verified, reason = service.verify_obligation(obligation)
    assert verified is True
    assert "verified" in reason.lower()

    obligation.obligation_text = "The board shall fund an imaginary lunar compliance programme."
    db.commit()
    verified, reason = service.verify_obligation(obligation)
    assert verified is False
    assert "verbatim" in reason.lower()


def test_citation_builder_uses_persisted_clause_only(db, sample_document):
    obligation = db.query(Obligation).one()
    citation = CitationService(db).for_obligation(obligation)
    assert citation["verified"] is True
    assert citation["regulator"] == "RBI"
    assert citation["clause_number"] == "1.1"
    assert citation["exact_source_text"] == obligation.obligation_text


def test_unverified_citation_blocks_approval_status_on_persist(db, users, sample_document):
    obligation = db.query(Obligation).one()
    obligation.obligation_text = "Invented obligation that was never present in the stored clause."
    db.commit()

    created = FindingService(db).persist_analysis(
        obligations=[obligation],
        mappings=[],
        gaps=[{"obligation_id": obligation.id, "gap_description": "Unverifiable draft", "gap_type": "OTHER"}],
        risks=[],
        user=users["officer"],
    )
    assert len(created) == 1
    assert created[0].citation_status == CitationStatus.CITATION_UNVERIFIED
    assert created[0].review_status == ReviewStatus.CITATION_UNVERIFIED

    stored = db.query(Finding).one()
    assert stored.citation_status == CitationStatus.CITATION_UNVERIFIED
