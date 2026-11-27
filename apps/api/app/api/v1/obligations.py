from __future__ import annotations

from fastapi import APIRouter, Depends

from ...models import User
from ...schemas.common import Paginated, PaginationParams
from ...schemas.obligation import CitationOut, ObligationOut
from ...services import ObligationService
from ..deps import get_current_user, get_obligation_service, pagination

router = APIRouter(prefix="/obligations", tags=["obligations"])


@router.get("", response_model=Paginated[ObligationOut])
def list_obligations(
    page: PaginationParams = Depends(pagination),
    regulator: str | None = None,
    department: str | None = None,
    review_status: str | None = None,
    citation_status: str | None = None,
    search: str | None = None,
    service: ObligationService = Depends(get_obligation_service),
    user: User = Depends(get_current_user),
) -> Paginated[ObligationOut]:
    filters = {
        "regulator": regulator,
        "department": department,
        "review_status": review_status,
        "citation_status": citation_status,
    }
    items, total = service.list(
        filters, page.page, page.page_size, page.sort_by, page.sort_order, search
    )
    return Paginated(
        items=[ObligationOut.model_validate(item) for item in items],
        total=total,
        page=page.page,
        page_size=page.page_size,
        pages=(total + page.page_size - 1) // page.page_size,
    )


@router.get("/{obligation_id}", response_model=ObligationOut)
def get_obligation(
    obligation_id: int,
    service: ObligationService = Depends(get_obligation_service),
    user: User = Depends(get_current_user),
) -> ObligationOut:
    return ObligationOut.model_validate(service.get(obligation_id))


@router.get("/{obligation_id}/citations", response_model=list[CitationOut])
def get_citations(
    obligation_id: int,
    service: ObligationService = Depends(get_obligation_service),
    user: User = Depends(get_current_user),
) -> list[CitationOut]:
    return [CitationOut.model_validate(item) for item in service.citations(obligation_id)]
