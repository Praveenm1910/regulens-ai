from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ...core.config import settings
from ...core.exceptions import ForbiddenError
from ...core.permissions import UserRole
from ...schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut
from ...services import AuthService
from ..deps import get_auth_service, get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, service: AuthService = Depends(get_auth_service)) -> TokenResponse:
    token, user = service.login(payload.email, payload.password)
    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
    current_user=Depends(get_current_user),
) -> UserOut:
    role = current_user.role if isinstance(current_user.role, UserRole) else UserRole(str(current_user.role))
    requested = payload.role
    if requested != UserRole.VIEWER and role not in {UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER}:
        raise ForbiddenError("Only administrators may assign elevated roles")
    if requested == UserRole.ADMIN and role != UserRole.ADMIN:
        raise ForbiddenError("Only administrators may create administrator accounts")
    return UserOut.model_validate(service.register(payload))


@router.get("/me", response_model=UserOut)
def me(user=Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)
