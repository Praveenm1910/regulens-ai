from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from ...core.permissions import UserRole
from ...models import User
from ...schemas.policy import PolicyOut
from ...services import PolicyService
from ..deps import get_current_user, get_policy_service, require_roles

router = APIRouter(prefix="/policies", tags=["policies"])
WRITE_ROLES = [UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER]


@router.post("/upload", response_model=PolicyOut, status_code=status.HTTP_201_CREATED)
async def upload_policy(
    file: UploadFile = File(...),
    policy_name: str = Form(...),
    policy_version: str = Form("1.0"),
    department: str | None = Form(None),
    service: PolicyService = Depends(get_policy_service),
    user: User = Depends(require_roles(*WRITE_ROLES)),
) -> PolicyOut:
    path, _ = service.storage.save(await file.read(), file.filename or "policy.txt", file.content_type)
    policy = service.upload(path, file.filename or "policy.txt", file.content_type, policy_name, user)
    policy.policy_version = policy_version
    policy.department = department or policy.department
    service.db.commit()
    return PolicyOut.model_validate(policy)


@router.get("", response_model=list[PolicyOut])
def list_policies(
    service: PolicyService = Depends(get_policy_service),
    user: User = Depends(get_current_user),
) -> list[PolicyOut]:
    return [PolicyOut.model_validate(policy) for policy in service.list()]


@router.get("/{policy_id}", response_model=PolicyOut)
def get_policy(
    policy_id: int,
    service: PolicyService = Depends(get_policy_service),
    user: User = Depends(get_current_user),
) -> PolicyOut:
    return PolicyOut.model_validate(service.get(policy_id))
