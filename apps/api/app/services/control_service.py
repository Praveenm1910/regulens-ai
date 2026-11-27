from __future__ import annotations

from sqlalchemy.orm import Session

from ..core.exceptions import NotFoundError
from ..models import Control, User
from ..repositories import ControlRepository, UserRepository
from ..schemas.control import ControlImportRow
from .audit_service import AuditService


class ControlService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = ControlRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)

    def list(self) -> list[dict]:
        return self.repository.list_enriched()

    def get(self, control_id: int) -> Control:
        return self.repository.get_or_fail(control_id)

    def import_controls(self, rows: list[ControlImportRow], user: User) -> tuple[int, int]:
        created = 0
        updated = 0
        for row in rows:
            owner = self.users.find_by_email(row.owner_email) if row.owner_email else None
            existing = self.repository.find_by_code(row.control_code)
            values = {
                "control_name": row.control_name,
                "description": row.description,
                "department": row.department,
                "owner_id": owner.id if owner else (existing.owner_id if existing else None),
                "implementation_status": row.implementation_status,
                "evidence_reference": row.evidence_reference,
            }
            if existing:
                self.repository.update(existing, values)
                updated += 1
                entity_id = existing.id
                action = "CONTROL_UPDATED"
            else:
                control = self.repository.create(Control(control_code=row.control_code, **values))
                created += 1
                entity_id = control.id
                action = "CONTROL_CREATED"
            self.audit.log(
                user_id=user.id,
                entity_type="Control",
                entity_id=entity_id,
                action=action,
                new=values,
            )
        self.db.commit()
        return created, updated

    def find_by_code(self, code: str) -> Control | None:
        return self.repository.find_by_code(code)

    def update_status(self, control_id: int, status: str, user: User) -> Control:
        control = self.repository.get_or_fail(control_id)
        if control is None:
            raise NotFoundError("Control not found")
        previous = {"implementation_status": str(control.implementation_status)}
        control.implementation_status = status
        self.db.flush()
        self.audit.log(
            user_id=user.id,
            entity_type="Control",
            entity_id=control_id,
            action="CONTROL_STATUS_UPDATED",
            previous=previous,
            new={"implementation_status": status},
        )
        self.db.commit()
        return control
