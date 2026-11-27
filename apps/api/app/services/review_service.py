from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from ..core.exceptions import CitationUnverifiedError, ForbiddenError, NotFoundError, ValidationError
from ..core.permissions import UserRole, can_review
from ..models import Finding, Review, User
from ..models.enums import ActionStatus, ReviewDecision, ReviewStatus
from ..repositories import ReviewRepository
from ..schemas.review import ReviewRequest
from .audit_service import AuditService
from .configuration_service import ConfigurationService
from .notification_service import NotificationService


class ReviewService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.reviews = ReviewRepository(db)
        self.audit = AuditService(db)
        self.config = ConfigurationService(db)
        self.notifications = NotificationService(db)

    @staticmethod
    def _require_reviewer(user: User) -> None:
        role = user.role if isinstance(user.role, UserRole) else UserRole(str(user.role))
        if not can_review(role):
            raise ForbiddenError("Only compliance officers and administrators may review findings")

    def _require_verified(self, finding: Finding) -> None:
        if not self.config.value("findings.require_verified_citations", True):
            return
        if finding.citation_status != "VERIFIED":
            raise CitationUnverifiedError(
                "Citation is unverified; approval and rejection are blocked until it is corrected"
            )

    def _require_control(self, finding: Finding) -> None:
        if not self.config.value("policies.require_control_for_high", False):
            return
        severity = finding.severity.value if hasattr(finding.severity, "value") else str(finding.severity)
        if severity in {"HIGH", "CRITICAL"} and finding.control_id is None:
            raise ValidationError("High and critical findings require a linked control")

    def _apply_changes(self, finding: Finding, payload: ReviewRequest) -> dict:
        previous: dict[str, str] = {}
        updates: dict[str, str] = {}
        if payload.severity:
            previous["severity"] = str(finding.severity)
            finding.severity = payload.severity
            updates["severity"] = payload.severity
        if payload.gap_description:
            previous["gap_description"] = str(finding.gap_description)
            finding.gap_description = payload.gap_description
            updates["gap_description"] = payload.gap_description
        if payload.policy_id is not None:
            previous["policy_id"] = str(finding.policy_id)
            finding.policy_id = payload.policy_id
            updates["policy_id"] = str(payload.policy_id)
        if payload.control_id is not None:
            previous["control_id"] = str(finding.control_id)
            finding.control_id = payload.control_id
            updates["control_id"] = str(payload.control_id)
        if payload.owner_id is not None:
            for action in finding.action_items:
                previous[f"owner_id:{action.id}"] = str(action.assigned_owner_id)
                action.assigned_owner_id = payload.owner_id
                updates[f"owner_id:{action.id}"] = str(payload.owner_id)
        if payload.due_date:
            try:
                parsed = date.fromisoformat(payload.due_date)
            except ValueError as exc:
                raise ValidationError("due_date must be an ISO date (YYYY-MM-DD)") from exc
            previous["due_date"] = str(finding.target_due_date)
            finding.target_due_date = parsed
            updates["due_date"] = parsed.isoformat()
            for action in finding.action_items:
                action.approved_due_date = parsed
        return {"previous": previous, "updated": updates}

    def _record(
        self,
        finding: Finding,
        user: User,
        decision: ReviewDecision,
        payload: ReviewRequest,
        changes: dict,
    ) -> Review:
        review = Review(
            finding_id=finding.id,
            reviewer_id=user.id,
            decision=decision,
            comments=payload.comments,
            previous_values=changes["previous"] or None,
            updated_values=changes["updated"] or None,
        )
        return self.reviews.create(review)

    def _complete(self, finding: Finding, user: User, decision: ReviewDecision, payload: ReviewRequest, changes: dict) -> dict:
        review = self._record(finding, user, decision, payload, changes)
        self.db.flush()
        self.audit.log(
            user_id=user.id,
            entity_type="Finding",
            entity_id=finding.id,
            action=f"REVIEW_{decision.value}",
            previous=changes["previous"] or None,
            new=changes["updated"] or None,
            reason=payload.reason or payload.comments,
        )
        self.db.commit()
        recipients = [
            action.assigned_owner_id for action in finding.action_items if action.assigned_owner_id is not None
        ]
        self.notifications.emit(
            "REVIEW_DECIDED",
            recipients,
            title=f"Finding review {decision.value.lower()}",
            message=f"Finding {finding.id} was {decision.value.lower()}.",
        )
        try:
            from ..core.realtime import realtime_broadcaster
            realtime_broadcaster.broadcast_sync(
                "FINDING_REVIEWED",
                {
                    "finding_id": finding.id,
                    "reviewer_id": user.id,
                    "reviewer_name": user.name,
                    "decision": decision.value,
                    "severity": getattr(finding.severity, "value", str(finding.severity)),
                },
            )
        except Exception:
            pass
        return {
            "id": review.id,
            "finding_id": finding.id,
            "reviewer_id": user.id,
            "reviewer_name": user.name,
            "decision": decision.value,
            "comments": payload.comments,
            "previous_values": changes["previous"] or None,
            "updated_values": changes["updated"] or None,
            "reviewed_at": review.reviewed_at,
        }

    def approve(self, finding_id: int, payload: ReviewRequest, user: User) -> dict:
        self._require_reviewer(user)
        finding = self.db.query(Finding).filter(Finding.id == finding_id).first()
        if finding is None:
            raise NotFoundError(f"Finding {finding_id} was not found")
        self._require_verified(finding)
        self._require_control(finding)
        changes = self._apply_changes(finding, payload)
        finding.review_status = ReviewStatus.APPROVED
        for action in finding.action_items:
            if action.status in {ActionStatus.DRAFT, ActionStatus.PENDING_APPROVAL}:
                action.status = ActionStatus.APPROVED
                action.approved_by_id = user.id
                action.approved_due_date = action.approved_due_date or action.suggested_due_date
        return self._complete(finding, user, ReviewDecision.APPROVED, payload, changes)

    def reject(self, finding_id: int, payload: ReviewRequest, user: User) -> dict:
        self._require_reviewer(user)
        finding = self.db.get(Finding, finding_id)
        if finding is None:
            raise NotFoundError(f"Finding {finding_id} was not found")
        self._require_verified(finding)
        if self.config.value("review.require_rejection_reason", True) and not (payload.reason or payload.comments):
            raise ValidationError("A reason or comment is required to reject a finding")
        changes = self._apply_changes(finding, payload)
        finding.review_status = ReviewStatus.REJECTED
        for action in finding.action_items:
            if action.status in {ActionStatus.DRAFT, ActionStatus.PENDING_APPROVAL}:
                action.status = ActionStatus.REJECTED
        return self._complete(finding, user, ReviewDecision.REJECTED, payload, changes)

    def edit(self, finding_id: int, payload: ReviewRequest, user: User) -> dict:
        self._require_reviewer(user)
        finding = self.db.get(Finding, finding_id)
        if finding is None:
            raise NotFoundError(f"Finding {finding_id} was not found")
        self._require_verified(finding)
        changes = self._apply_changes(finding, payload)
        return self._complete(finding, user, ReviewDecision.EDITED, payload, changes)

    def request_reanalysis(self, finding_id: int, payload: ReviewRequest, user: User) -> dict:
        self._require_reviewer(user)
        finding = self.db.get(Finding, finding_id)
        if finding is None:
            raise NotFoundError(f"Finding {finding_id} was not found")
        changes = self._apply_changes(finding, payload)
        finding.review_status = ReviewStatus.NEEDS_REANALYSIS
        return self._complete(finding, user, ReviewDecision.REANALYSIS_REQUESTED, payload, changes)

    def list_for_finding(self, finding_id: int) -> list[dict]:
        return self.reviews.for_finding(finding_id)
