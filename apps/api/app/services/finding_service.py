from __future__ import annotations

from sqlalchemy.orm import Session

from ..core.exceptions import NotFoundError, ValidationError
from ..models import Finding, Obligation, User
from ..models.enums import CitationStatus, MappingStatus, ReviewStatus, Severity
from ..repositories import ActionRepository, FindingRepository, ReviewRepository
from ..schemas.finding import FindingPatch
from .audit_service import AuditService
from .citation_service import CitationService
from .configuration_service import ConfigurationService


class FindingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = FindingRepository(db)
        self.reviews = ReviewRepository(db)
        self.audit = AuditService(db)
        self.citations = CitationService(db)
        self.config = ConfigurationService(db)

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

    def get(self, finding_id: int) -> Finding:
        return self.repository.get_or_fail(finding_id)

    def detail(self, finding_id: int) -> dict:
        data = self.repository.get_enriched(finding_id)
        if data is None:
            raise NotFoundError(f"Finding {finding_id} was not found")
        finding = self.get(finding_id)
        data["citations"] = [self.citations.for_obligation(finding.obligation)]
        data["reviews"] = self.reviews.for_finding(finding_id)
        actions, _ = ActionRepository(self.db).list_enriched(
            {"finding_id": finding_id},
            page=1,
            page_size=100,
            sort_by="id",
            sort_order="asc",
        )
        data["actions"] = actions
        return data

    def persist_analysis(
        self,
        *,
        obligations: list[Obligation],
        mappings: list[dict],
        gaps: list[dict],
        risks: list[dict],
        user: User | None,
    ) -> list[Finding]:
        """Persist source-grounded AI drafts. Never sets APPROVED."""
        obligation_map = {obligation.id: obligation for obligation in obligations}
        mapping_map = {mapping["obligation_id"]: mapping for mapping in mappings}
        risk_map = {risk["obligation_id"]: risk for risk in risks}
        existing_ids = {
            row[0]
            for row in self.db.query(Finding.obligation_id)
            .filter(Finding.obligation_id.in_(list(obligation_map.keys()) or [0]))
            .all()
        }
        created: list[Finding] = []
        max_per_obligation = int(self.config.value("findings.max_open_per_obligation", 1))
        per_obligation_count: dict[int, int] = {}
        for gap in gaps:
            obligation_id = int(gap["obligation_id"])
            if obligation_id in existing_ids or obligation_id not in obligation_map:
                continue
            if per_obligation_count.get(obligation_id, 0) >= max_per_obligation:
                continue
            per_obligation_count[obligation_id] = per_obligation_count.get(obligation_id, 0) + 1
            obligation = obligation_map[obligation_id]
            mapping = mapping_map.get(obligation_id, {})
            risk = risk_map.get(obligation_id, {})
            verified, _ = self.citations.verify_obligation(obligation)
            confidence = min(
                float(obligation.confidence_score or 0.5),
                float(mapping.get("confidence_score") or 0.7),
                float(risk.get("confidence_score") or 0.7),
                float(self.config.value("risk.confidence_cap", 0.95)),
            )
            human_review_below = float(self.config.value("findings.human_review_below", 0.65))
            review_status = (
                ReviewStatus.NEEDS_REANALYSIS.value if confidence < human_review_below else ReviewStatus.PENDING.value
            )
            finding = Finding(
                obligation_id=obligation_id,
                policy_id=mapping.get("policy_id"),
                control_id=mapping.get("control_id"),
                gap_description=gap["gap_description"],
                gap_type=gap.get("gap_type", "OTHER"),
                mapping_status=mapping.get("mapping_status", MappingStatus.NEEDS_REVIEW.value),
                severity=risk.get("severity", Severity.MEDIUM.value),
                confidence_score=round(confidence, 2),
                rationale=(gap.get("rationale", "") + " " + risk.get("rationale", "")).strip(),
                review_status=review_status if verified else ReviewStatus.CITATION_UNVERIFIED.value,
                citation_status=CitationStatus.VERIFIED.value if verified else CitationStatus.CITATION_UNVERIFIED.value,
            )
            self.repository.create(finding)
            created.append(finding)
            obligation.review_status = finding.review_status
            self.audit.log(
                user_id=user.id if user else None,
                entity_type="Finding",
                entity_id=finding.id,
                action="FINDING_CREATED",
                new={
                    "severity": finding.severity.value if hasattr(finding.severity, "value") else finding.severity,
                    "mapping_status": finding.mapping_status.value
                    if hasattr(finding.mapping_status, "value")
                    else finding.mapping_status,
                    "citation_status": finding.citation_status.value
                    if hasattr(finding.citation_status, "value")
                    else finding.citation_status,
                },
                reason="AI-generated draft requiring officer review",
            )
        self.db.commit()
        return created

    def patch(self, finding_id: int, patch: FindingPatch, user: User) -> Finding:
        if patch.review_status == ReviewStatus.APPROVED.value and self.config.value("rules.auto_approval_forbidden", True):
            raise ValidationError("Findings must be approved through the reviewer workflow")
        finding = self.get(finding_id)
        previous: dict[str, str] = {}
        values = patch.model_dump(exclude_unset=True, exclude={"reason"})
        for key, value in values.items():
            if key == "due_date":
                continue
            if value is None and key not in {"policy_id", "control_id", "review_status"}:
                continue
            previous[key] = str(getattr(finding, key, None))
            setattr(finding, key, value)
        self.db.flush()
        if patch.due_date is not None:
            finding.target_due_date = patch.due_date
            for action in finding.action_items:
                action.approved_due_date = patch.due_date
        self.audit.log(
            user_id=user.id,
            entity_type="Finding",
            entity_id=finding_id,
            action="FINDING_UPDATED",
            previous=previous,
            new={key: str(value) for key, value in values.items()},
            reason=patch.reason,
        )
        self.db.commit()
        return self.get(finding_id)

    def analyze(
        self, obligation_ids: list[int] | None, document_id: int | None, user: User, create_actions: bool = True
    ):
        from .workflow_service import WorkflowService

        if document_id is None:
            raise NotFoundError("document_id is required to run a regulatory analysis")
        return WorkflowService(self.db).run_analysis(
            document_id, user, obligation_ids=obligation_ids, create_actions=create_actions
        )
