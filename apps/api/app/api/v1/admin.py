from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ...core.exceptions import ValidationError
from ...models import User
from ...schemas.profile import ProfileUpdate, UserOut, UserRoleUpdate
from ...schemas.settings import (
    AdminSettingsOut,
    SettingEntryOut,
    SettingHistoryOut,
    SettingReset,
    SettingUpdate,
    SettingUpdateRequest,
    SettingValidationOut,
    SettingVersionOut,
)
from ...services import ConfigurationService, ProfileService
from ..deps import (
    get_configuration_service,
    get_profile_service,
    require_admin,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/settings", response_model=AdminSettingsOut)
def get_settings(service: ConfigurationService = Depends(get_configuration_service), _: User = Depends(require_admin)):
    return service.all()


@router.get("/settings/versions", response_model=list[SettingVersionOut])
def get_versions(
    service: ConfigurationService = Depends(get_configuration_service),
    _: User = Depends(require_admin),
):
    return service.versions()


@router.get("/settings/history", response_model=list[SettingHistoryOut])
def get_history(
    section: str | None = Query(default=None),
    key: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    service: ConfigurationService = Depends(get_configuration_service),
    _: User = Depends(require_admin),
):
    return service.history(section=section, key=key, limit=limit)


@router.post("/settings/validate", response_model=SettingValidationOut)
def validate_setting(
    payload: SettingUpdate,
    section: str = Query(...),
    key: str = Query(...),
    service: ConfigurationService = Depends(get_configuration_service),
    _: User = Depends(require_admin),
):
    try:
        normalized = service.validate(section, key, payload.value)
    except ValidationError as exc:
        return SettingValidationOut(section=section, key=key, valid=False, message=exc.message)
    return SettingValidationOut(section=section, key=key, valid=True, normalized_value=normalized)


@router.put("/settings/{section}/{key}", response_model=SettingEntryOut)
def update_setting(
    section: str,
    key: str,
    payload: SettingUpdateRequest,
    service: ConfigurationService = Depends(get_configuration_service),
    admin: User = Depends(require_admin),
):
    return service.update(section, key, payload.value, admin.id, payload.reason)


@router.post("/settings/{section}/{key}/reset", response_model=SettingEntryOut)
def reset_setting(
    section: str,
    key: str,
    payload: SettingReset,
    service: ConfigurationService = Depends(get_configuration_service),
    admin: User = Depends(require_admin),
):
    return service.reset(section, key, admin.id, payload.reason)


@router.get("/users", response_model=list[UserOut])
def list_users(
    service: ProfileService = Depends(get_profile_service),
    _: User = Depends(require_admin),
):
    return [UserOut.model_validate(user) for user in service.list_users()]


@router.patch("/users/{user_id}/access", response_model=UserOut)
def update_user_access(
    user_id: int,
    payload: UserRoleUpdate,
    service: ProfileService = Depends(get_profile_service),
    admin: User = Depends(require_admin),
):
    return UserOut.model_validate(service.update_role(user_id, payload, admin))


@router.put("/users/{user_id}/profile", response_model=UserOut)
def update_user_profile(
    user_id: int,
    payload: ProfileUpdate,
    service: ProfileService = Depends(get_profile_service),
    admin: User = Depends(require_admin),
):
    return UserOut.model_validate(service.update_user(user_id, payload, admin))
