from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ...core.permissions import UserRole
from ...models import User
from ...schemas.control import ControlImportRequest, ControlOut
from ...schemas.common import MessageResponse
from ...services import ControlService
from ..deps import get_control_service, get_current_user, require_roles

router = APIRouter(prefix="/controls", tags=["controls"])


@router.post("/import", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def import_controls(
    payload: ControlImportRequest,
    service: ControlService = Depends(get_control_service),
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER)),
) -> MessageResponse:
    created, updated = service.import_controls(payload.controls, user)
    return MessageResponse(
        message=f"Imported {created} control(s), updated {updated} existing control(s)",
        detail=f"{created}/{updated}",
    )


@router.get("", response_model=list[ControlOut])
def list_controls(
    service: ControlService = Depends(get_control_service),
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER, UserRole.CONTROL_OWNER, UserRole.VIEWER)),
) -> list[ControlOut]:
    return [ControlOut.model_validate(control) for control in service.list()]


@router.get("/{control_id}", response_model=ControlOut)
def get_control(
    control_id: int,
    service: ControlService = Depends(get_control_service),
    user: User = Depends(get_current_user),
) -> ControlOut:
    return ControlOut.model_validate({**service.get(control_id).__dict__, "owner_name": None})
