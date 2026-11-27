from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.exceptions import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError
from ..core.permissions import UserRole
from ..core.security import hash_password, verify_password
from ..models import User
from ..repositories import UserRepository
from ..schemas.profile import ChangePasswordRequest, ProfileUpdate, UserRoleUpdate
from .audit_service import AuditService
from .configuration_service import ConfigurationService


class ProfileService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.audit = AuditService(db)
        self.config = ConfigurationService(db)

    @staticmethod
    def _validate_actor(actor: User) -> None:
        role = actor.role if isinstance(actor.role, UserRole) else UserRole(str(actor.role))
        if role != UserRole.ADMIN:
            raise ForbiddenError("Only administrators may manage other users")

    def list_users(self) -> list[User]:
        return list(self.db.scalars(select(User).order_by(User.id)).all())

    def _find_user(self, user_id: int) -> User:
        user = self.db.get(User, user_id)
        if user is None:
            raise NotFoundError(f"User {user_id} was not found")
        return user

    def _apply(self, user: User, payload: ProfileUpdate, actor: User, *, admin: bool) -> User:
        if not admin and not self.config.value("users.self_service_profile", True):
            raise ForbiddenError("Profile editing is disabled by configuration")
        email = payload.email.lower()
        if not admin and email != user.email.lower() and not self.config.value("users.allow_email_change", True):
            raise ForbiddenError("Email changes are disabled by configuration")
        existing = self.users.find_by_email(email)
        if existing is not None and existing.id != user.id:
            raise ConflictError("An account with this email already exists")
        previous = {
            field: str(getattr(user, field))
            for field in (
                "name", "first_name", "last_name", "email", "phone", "job_title",
                "department", "organization", "avatar_url", "timezone", "preferred_language",
            )
        }
        new_values = payload.model_dump()
        new_values["email"] = email
        for field, value in new_values.items():
            setattr(user, field, value)
        user.updated_at = datetime.utcnow()
        self.db.flush()
        redact = bool(self.config.value("audit.redact_payloads"))
        self.audit.log(
            user_id=actor.id,
            entity_type="User",
            entity_id=user.id,
            action="PROFILE_UPDATED",
            previous={key: value for key, value in previous.items() if value != "None"} if not redact else None,
            new={key: str(value) for key, value in new_values.items() if value is not None} if not redact else None,
            reason="Administrator update" if admin else "Self-service profile update",
        )
        self.db.commit()
        return user

    def update_self(self, user_id: int, payload: ProfileUpdate) -> User:
        user = self._find_user(user_id)
        return self._apply(user, payload, user, admin=False)

    def update_user(self, user_id: int, payload: ProfileUpdate, actor: User) -> User:
        self._validate_actor(actor)
        user = self._find_user(user_id)
        return self._apply(user, payload, actor, admin=True)

    def change_password(self, user_id: int, payload: ChangePasswordRequest) -> None:
        user = self._find_user(user_id)
        if not verify_password(payload.current_password, user.password_hash):
            raise UnauthorizedError("Current password is incorrect")
        if payload.new_password == payload.current_password:
            raise ValidationError("New password must differ from the current password")
        user.password_hash = hash_password(payload.new_password)
        user.updated_at = datetime.utcnow()
        self.db.flush()
        self.audit.log(
            user_id=user.id,
            entity_type="User",
            entity_id=user.id,
            action="PASSWORD_CHANGED",
            previous=None,
            new=None,
            reason="Password changed through secure workflow",
        )
        self.db.commit()

    def update_role(self, user_id: int, payload: UserRoleUpdate, actor: User) -> User:
        self._validate_actor(actor)
        user = self._find_user(user_id)
        previous: dict[str, str] = {}
        if payload.role is not None:
            previous["role"] = str(user.role)
            user.role = payload.role
        if payload.is_active is not None:
            if not payload.is_active:
                role = user.role if isinstance(user.role, UserRole) else UserRole(str(user.role))
                if role == UserRole.ADMIN:
                    admins = self.db.scalar(
                        select(func.count()).select_from(User).where(User.role == UserRole.ADMIN, User.is_active.is_(True))
                    ) or 0
                    if admins <= 1:
                        raise ValidationError("At least one active administrator must remain")
            previous["is_active"] = str(user.is_active)
            user.is_active = payload.is_active
        user.updated_at = datetime.utcnow()
        self.db.flush()
        self.audit.log(
            user_id=actor.id,
            entity_type="User",
            entity_id=user.id,
            action="USER_ACCESS_UPDATED",
            previous=previous,
            new={key: str(value) for key, value in payload.model_dump(exclude={"reason"}).items() if value is not None},
            reason=payload.reason,
        )
        self.db.commit()
        return user
