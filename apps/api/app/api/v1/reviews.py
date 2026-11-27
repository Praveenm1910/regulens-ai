from __future__ import annotations

from fastapi import APIRouter, Depends

from ...core.permissions import UserRole
from ...models import User
from ...schemas.review import ReviewOut, ReviewRequest
from ...services import ReviewService
from ..deps import get_current_user, get_review_service, require_roles

router = APIRouter(prefix="/reviews", tags=["reviews"])
OFFICERS = [UserRole.COMPLIANCE_OFFICER, UserRole.ADMIN]


@router.post("/{finding_id}/approve", response_model=ReviewOut)
def approve(
    finding_id: int,
    payload: ReviewRequest | None = None,
    service: ReviewService = Depends(get_review_service),
    user: User = Depends(require_roles(*OFFICERS)),
) -> ReviewOut:
    return ReviewOut.model_validate(service.approve(finding_id, payload or ReviewRequest(), user))


@router.post("/{finding_id}/reject", response_model=ReviewOut)
def reject(
    finding_id: int,
    payload: ReviewRequest | None = None,
    service: ReviewService = Depends(get_review_service),
    user: User = Depends(require_roles(*OFFICERS)),
) -> ReviewOut:
    return ReviewOut.model_validate(service.reject(finding_id, payload or ReviewRequest(), user))


@router.post("/{finding_id}/edit", response_model=ReviewOut)
def edit(
    finding_id: int,
    payload: ReviewRequest,
    service: ReviewService = Depends(get_review_service),
    user: User = Depends(require_roles(*OFFICERS)),
) -> ReviewOut:
    return ReviewOut.model_validate(service.edit(finding_id, payload, user))


@router.post("/{finding_id}/request-reanalysis", response_model=ReviewOut)
def request_reanalysis(
    finding_id: int,
    payload: ReviewRequest | None = None,
    service: ReviewService = Depends(get_review_service),
    user: User = Depends(require_roles(*OFFICERS)),
) -> ReviewOut:
    return ReviewOut.model_validate(service.request_reanalysis(finding_id, payload or ReviewRequest(), user))


@router.get("/{finding_id}/history", response_model=list[ReviewOut])
def history(
    finding_id: int,
    service: ReviewService = Depends(get_review_service),
    user: User = Depends(get_current_user),
) -> list[ReviewOut]:
    return [ReviewOut.model_validate(item) for item in service.list_for_finding(finding_id)]
