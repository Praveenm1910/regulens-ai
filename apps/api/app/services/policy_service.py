from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from ..core.exceptions import ProcessingError
from ..document_processing import clean_text, extract_docx
from ..models import Policy, User
from ..repositories import PolicyRepository
from .audit_service import AuditService
from .storage_service import StorageService


class PolicyService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = PolicyRepository(db)
        self.audit = AuditService(db)
        self.storage = StorageService()

    def list(self) -> list[Policy]:
        return list(self.repository.list(sort_by="policy_name", sort_order="asc")[0])

    def get(self, policy_id: int) -> Policy:
        return self.repository.get_or_fail(policy_id)

    def create(
        self,
        *,
        policy_name: str,
        policy_content: str,
        policy_version: str = "1.0",
        department: str | None = None,
        effective_date=None,
        approval_status: str = "APPROVED",
        source_path: str | None = None,
        user: User | None = None,
    ) -> Policy:
        existing = self.repository.find_by_name(policy_name)
        if existing:
            existing.policy_content = policy_content
            existing.policy_version = policy_version
            existing.approval_status = approval_status
            self.db.flush()
            self.audit.log(
                user_id=user.id if user else None,
                entity_type="Policy",
                entity_id=existing.id,
                action="POLICY_UPDATED",
                new={"policy_version": policy_version, "approval_status": approval_status},
            )
            self.db.commit()
            return existing
        policy = Policy(
            policy_name=policy_name,
            policy_version=policy_version,
            policy_content=policy_content,
            department=department,
            effective_date=effective_date,
            approval_status=approval_status,
            source_path=source_path,
        )
        created = self.repository.create(policy)
        self.audit.log(
            user_id=user.id if user else None,
            entity_type="Policy",
            entity_id=created.id,
            action="POLICY_CREATED",
            new={"policy_name": policy_name, "approval_status": approval_status},
        )
        self.db.commit()
        return created

    def upload(self, file_path: str, filename: str, content_type: str | None, policy_name: str, user: User) -> Policy:
        suffix = Path(filename).suffix.lower()
        try:
            if suffix == ".docx":
                content = extract_docx(file_path)
            else:
                content = clean_text(Path(file_path).read_text(encoding="utf-8", errors="replace"))
        except OSError as exc:
            raise ProcessingError(f"Unable to read policy file: {exc}") from exc
        if not content.strip():
            raise ProcessingError("Policy document contains no readable text")
        return self.create(
            policy_name=policy_name,
            policy_content=content,
            department=user.department,
            source_path=file_path,
            user=user,
        )
