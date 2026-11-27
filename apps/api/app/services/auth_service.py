from __future__ import annotations

from sqlalchemy.orm import Session

from ..core.exceptions import ConflictError, UnauthorizedError
from ..core.permissions import UserRole
from ..core.security import create_access_token, hash_password, verify_password
from ..models import User
from ..repositories import UserRepository
from ..schemas.auth import RegisterRequest
from .configuration_service import ConfigurationService


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.config = ConfigurationService(db)

    def register(self, payload: RegisterRequest) -> User:
        if "role" not in payload.model_fields_set:
            default_role = str(self.config.value("users.default_role", "VIEWER"))
            payload.role = UserRole(default_role)
        if self.users.find_by_email(payload.email.lower()) is not None:
            raise ConflictError("An account with this email already exists")
        user = User(
            name=payload.name,
            email=payload.email.lower(),
            password_hash=hash_password(payload.password),
            role=payload.role,
            department=payload.department,
            timezone=str(self.config.value("general.default_timezone", "UTC")),
            preferred_language=str(self.config.value("general.default_language", "en")),
            is_active=True,
        )
        created = self.users.create(user)
        self.db.commit()
        return created

    def login(self, email: str, password: str) -> tuple[str, User]:
        user = self.users.find_by_email(email.lower())
        if user is None or not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise UnauthorizedError("Account is inactive")
        return create_access_token(user.id, {"role": user.role.value}), user

    def me(self, user_id: int) -> User:
        user = self.users.get_or_fail(user_id)
        if not user.is_active:
            raise UnauthorizedError("Account is inactive")
        return user

    def ensure_demo_users(self) -> None:
        """Idempotent demo account bootstrap used by the seed script."""
        demo_users = [
            ("Aarav Mehta", "officer@regulens.demo", "DemoPass123!", UserRole.COMPLIANCE_OFFICER, "Compliance"),
            ("Priya Nair", "owner@regulens.demo", "DemoPass123!", UserRole.CONTROL_OWNER, "IT Security"),
            ("Vikram Rao", "viewer@regulens.demo", "DemoPass123!", UserRole.VIEWER, "Risk"),
            ("Admin User", "admin@regulens.demo", "DemoPass123!", UserRole.ADMIN, "Administration"),
        ]
        for name, email, password, role, department in demo_users:
            if self.users.find_by_email(email) is None:
                self.users.create(
                    User(
                        name=name,
                        email=email,
                        password_hash=hash_password(password),
                        role=role,
                        department=department,
                        is_active=True,
                    )
                )
        self.db.commit()
