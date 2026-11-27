from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ...core.permissions import UserRole
from ...models import User
from ...schemas.action_plan import ActionOut, ActionPatch, GenerateActionsRequest
from ...schemas.common import MessageResponse, Paginated, PaginationParams
from ...services import ActionPlanService, FindingService
from ..deps import (
    get_action_service,
    get_current_user,
    get_finding_service,
    pagination,
    require_roles,
)

router = APIRouter(prefix="/action-plans", tags=["action-plans"])


@router.post("/generate", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def generate_actions(
    payload: GenerateActionsRequest,
    service: ActionPlanService = Depends(get_action_service),
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER)),
) -> MessageResponse:
    created = service.generate_for_request(payload.finding_ids, payload.document_id, user)
    return MessageResponse(message=f"Generated {len(created)} draft action(s)", detail="Officer approval required")


@router.get("", response_model=Paginated[ActionOut])
def list_actions(
    page: PaginationParams = Depends(pagination),
    status_filter: str | None = None,
    priority: str | None = None,
    assigned_owner_id: int | None = None,
    service: ActionPlanService = Depends(get_action_service),
    user: User = Depends(get_current_user),
) -> Paginated[ActionOut]:
    filters = {
        "status": status_filter,
        "priority": priority,
        "assigned_owner_id": assigned_owner_id,
    }
    items, total = service.list(filters, page.page, page.page_size, page.sort_by, page.sort_order)
    return Paginated(
        items=[ActionOut.model_validate(item) for item in items],
        total=total,
        page=page.page,
        page_size=page.page_size,
        pages=(total + page.page_size - 1) // page.page_size,
    )


@router.get("/{action_id}", response_model=ActionOut)
def get_action(
    action_id: int,
    service: ActionPlanService = Depends(get_action_service),
    user: User = Depends(get_current_user),
) -> ActionOut:
    return ActionOut.model_validate(service.get(action_id))


@router.patch("/{action_id}", response_model=ActionOut)
def patch_action(
    action_id: int,
    payload: ActionPatch,
    service: ActionPlanService = Depends(get_action_service),
    user: User = Depends(get_current_user),
) -> ActionOut:
    item = service.update(action_id, payload, user)
    return ActionOut.model_validate(service.get(item.id))
