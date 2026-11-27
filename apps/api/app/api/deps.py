from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..core.exceptions import ForbiddenError, UnauthorizedError
from ..core.permissions import UserRole
from ..core.security import decode_access_token
from ..database.session import get_db
from ..models import User
from ..repositories import UserRepository
from ..schemas.common import PaginationParams
from ..services import (
    ActionPlanService,
    AuditService,
    AuthService,
    ConfigurationService,
    ControlService,
    DashboardService,
    FindingService,
    NotificationService,
    ObligationService,
    PolicyService,
    ProfileService,
    QAService,
    RegulationService,
    ReviewService,
)

security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedError("Authentication credentials were not provided")
    payload = decode_access_token(credentials.credentials)
    try:
        user_id = int(payload["sub"])
    except (ValueError, KeyError, TypeError) as exc:
        raise UnauthorizedError("Invalid token subject") from exc
    user = UserRepository(db).get(user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User account is not active")
    return user


def require_roles(*roles: UserRole) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        role = user.role if isinstance(user.role, UserRole) else UserRole(str(user.role))
        if role not in roles:
            raise ForbiddenError(f"Requires one of: {', '.join(role.value for role in roles)}")
        return user

    return dependency


require_admin = require_roles(UserRole.ADMIN)


def pagination(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    sort_by: str | None = Query(None),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size, sort_by=sort_by, sort_order=sort_order)


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def get_regulation_service(db: Session = Depends(get_db)) -> RegulationService:
    return RegulationService(db)


def get_obligation_service(db: Session = Depends(get_db)) -> ObligationService:
    return ObligationService(db)


def get_policy_service(db: Session = Depends(get_db)) -> PolicyService:
    return PolicyService(db)


def get_control_service(db: Session = Depends(get_db)) -> ControlService:
    return ControlService(db)


def get_finding_service(db: Session = Depends(get_db)) -> FindingService:
    return FindingService(db)


def get_action_service(db: Session = Depends(get_db)) -> ActionPlanService:
    return ActionPlanService(db)


def get_review_service(db: Session = Depends(get_db)) -> ReviewService:
    return ReviewService(db)


def get_audit_service(db: Session = Depends(get_db)) -> AuditService:
    return AuditService(db)


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    return DashboardService(db)


def get_qa_service(db: Session = Depends(get_db)) -> QAService:
    return QAService(db)


def get_configuration_service(db: Session = Depends(get_db)) -> ConfigurationService:
    return ConfigurationService(db)


def get_profile_service(db: Session = Depends(get_db)) -> ProfileService:
    return ProfileService(db)


def get_notification_service(db: Session = Depends(get_db)) -> NotificationService:
    return NotificationService(db)


def get_request_context(request: Request) -> dict:
    return {"path": request.url.path, "method": request.method}
