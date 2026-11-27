from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy.orm import Session

from ..agents import ActionPlanAgent
from ..agents.inputs import ActionPlanInput
from ..core.exceptions import CitationUnverifiedError, ForbiddenError, NotFoundError
from ..core.permissions import UserRole, can_review
from ..models import ActionItem, Finding, User
from ..models.enums import ActionStatus, Severity
from ..repositories import ActionRepository, FindingRepository, UserRepository
from ..schemas.action_plan import ActionPatch
from .audit_service import AuditService
from .configuration_service import ConfigurationService


class ActionPlanService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = ActionRepository(db)
        self.findings = FindingRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)
        self.config = ConfigurationService(db)
        self.provider = self.config.llm_provider()

    def list(
        self, filters: dict | None, page: int, page_size: int, sort_by: str | None, sort_order: str
    ) -> tuple[list[dict], int]:
        return self.repository.list_enriched(filters, page=page, page_size=page_size, sort_by=sort_by, sort_order=sort_order)

    def get(self, action_id: int) -> dict:
        data = self.repository.get_enriched(action_id)
        if data is None:
            raise NotFoundError(f"Action item {action_id} was not found")
        return data

    def _owner_for_role(self, role: str) -> int | None:
        from sqlalchemy import select

        role_name = next(
            (
                candidate
                for candidate in UserRole
                if candidate.value.lower() in role.lower() or role.lower() in candidate.value.lower()
            ),
            None,
        )
        if role_name:
            user = self.db.scalar(select(User).where(User.role == role_name, User.is_active.is_(True)).limit(1))
            if user:
                return user.id
        return None

    def generate(self, findings: list[Finding], user: User) -> list[ActionItem]:
        if not findings:
            return []
        payload = ActionPlanInput(
            findings=[
                {
                    "id": finding.id,
                    "gap_description": finding.gap_description,
                    "severity": finding.severity.value if hasattr(finding.severity, "value") else finding.severity,
                    "responsible_role": finding.obligation.responsible_role,
                    "clause_reference": (
                        f"{finding.obligation.clause.clause_number} — "
                        f"{finding.obligation.clause.document.document_title}"
                    )
                    if finding.obligation.clause and finding.obligation.clause.document
                    else "",
                }
                for finding in findings
            ]
        )
        result = ActionPlanAgent(self.provider).run(payload)
        created: list[ActionItem] = []
        existing_by_finding = {row[0] for row in self.db.query(ActionItem.finding_id).all()}
        for action in result.value.actions:
            if action.finding_id in existing_by_finding:
                continue
            if self.config.value("actions.require_evidence", True) and not (action.required_evidence or "").strip():
                continue
            severity = action.priority if action.priority in {s.value for s in Severity} else "MEDIUM"
            item = ActionItem(
                finding_id=action.finding_id,
                title=action.title,
                task_description=action.description,
                assigned_owner_id=self._owner_for_role(action.owner_role)
                if self.config.value("actions.auto_assign_owners", True)
                else None,
                suggested_due_date=action.suggested_due_date,
                priority=severity,
                required_evidence=action.required_evidence,
                source_clause_reference=action.source_clause_reference,
                status=ActionStatus.PENDING_APPROVAL,
            )
            self.repository.create(item)
            created.append(item)
            self.audit.log(
                user_id=user.id,
                entity_type="ActionItem",
                entity_id=item.id,
                action="ACTION_DRAFT_GENERATED",
                new={"finding_id": item.finding_id, "status": item.status.value},
                reason="AI draft; officer approval required before official assignment",
            )
        self.db.commit()
        return created

    def generate_for_request(
        self, finding_ids: list[int] | None, document_id: int | None, user: User
    ) -> list[ActionItem]:
        from sqlalchemy import select

        if finding_ids:
            findings = list(self.db.scalars(select(Finding).where(Finding.id.in_(finding_ids))).all())
        elif document_id:
            findings = self.findings.list_for_document(document_id)
        else:
            findings = list(self.db.scalars(select(Finding)).all())
        return self.generate(findings, user)

    def update(self, action_id: int, patch: ActionPatch, user: User) -> ActionItem:
        item = self.repository.get_or_fail(action_id)
        role = user.role if isinstance(user.role, UserRole) else UserRole(str(user.role))
        if role == UserRole.CONTROL_OWNER and item.assigned_owner_id != user.id:
            raise ForbiddenError("Control owners may only update action items assigned to them")
        if patch.status == ActionStatus.APPROVED.value:
            if not can_review(role):
                raise ForbiddenError("Only compliance officers may approve action items")
            if self.config.value("findings.require_verified_citations", True) and item.finding.citation_status != "VERIFIED":
                raise CitationUnverifiedError("Unverified citation: approval is blocked until the citation is corrected")
        previous: dict[str, str] = {}
        values = patch.model_dump(exclude_unset=True, exclude={"reason"})
        for key, value in values.items():
            if value is None:
                continue
            previous[key] = str(getattr(item, key, None))
            setattr(item, key, value)
        if patch.status == ActionStatus.APPROVED.value:
            item.approved_by_id = user.id
            days = int(self.config.value("actions.default_due_days", 30))
            item.approved_due_date = item.approved_due_date or item.suggested_due_date or (date.today() + timedelta(days=days))
            item.status = ActionStatus.APPROVED
        self.db.flush()
        self.audit.log(
            user_id=user.id,
            entity_type="ActionItem",
            entity_id=action_id,
            action="ACTION_UPDATED",
            previous=previous,
            new={key: str(value) for key, value in values.items()},
            reason=patch.reason,
        )
        self.db.commit()
        return self.repository.get_or_fail(action_id)
