from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends

from ...models import User
from ...schemas.audit import AuditLogOut
from ...schemas.common import Paginated, PaginationParams
from ...services import AuditService
from ..deps import get_audit_service, get_current_user, pagination

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=Paginated[AuditLogOut])
def list_audit_logs(
    page: PaginationParams = Depends(pagination),
    entity_type: str | None = None,
    entity_id: str | None = None,
    action: str | None = None,
    user_id: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    search: str | None = None,
    service: AuditService = Depends(get_audit_service),
    user: User = Depends(get_current_user),
) -> Paginated[AuditLogOut]:
    filters = {
        "entity_type": entity_type,
        "entity_id": entity_id,
        "action": action,
        "user_id": user_id,
        "date_from": date_from,
        "date_to": date_to,
        "search": search,
    }
    items, total = service.list(
        filters, page.page, page.page_size, page.sort_by, page.sort_order
    )
    return Paginated(
        items=[AuditLogOut.model_validate(item) for item in items],
        total=total,
        page=page.page,
        page_size=page.page_size,
        pages=(total + page.page_size - 1) // page.page_size,
    )


@router.get("/{log_id}", response_model=AuditLogOut)
def get_audit_log(
    log_id: int,
    service: AuditService = Depends(get_audit_service),
    user: User = Depends(get_current_user),
) -> AuditLogOut:
    return AuditLogOut.model_validate(service.get(log_id))
