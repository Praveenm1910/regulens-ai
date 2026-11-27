from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ...core.exceptions import ForbiddenError
from ...core.permissions import UserRole, can_view_findings
from ...models import User
from ...schemas.common import MessageResponse, Paginated, PaginationParams
from ...schemas.finding import AnalyzeRequest, FindingDetail, FindingOut, FindingPatch
from ...services import FindingService
from ..deps import get_current_user, get_finding_service, pagination, require_roles

router = APIRouter(prefix="/findings", tags=["findings"])


@router.post("/analyze", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def analyze_findings(
    payload: AnalyzeRequest,
    service: FindingService = Depends(get_finding_service),
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER)),
) -> MessageResponse:
    result = service.analyze(payload.obligation_ids, payload.document_id, user, payload.create_actions)
    return MessageResponse(
        message=(
            f"Analysis completed with status {result['status']}; "
            f"{len(result['finding_ids'])} finding(s) queued for human review"
        ),
        detail=str(result["workflow_run_id"]),
    )


@router.get("", response_model=Paginated[FindingOut])
def list_findings(
    page: PaginationParams = Depends(pagination),
    severity: str | None = None,
    review_status: str | None = None,
    mapping_status: str | None = None,
    citation_status: str | None = None,
    regulator: str | None = None,
    search: str | None = None,
    service: FindingService = Depends(get_finding_service),
    user: User = Depends(get_current_user),
) -> Paginated[FindingOut]:
    role = user.role if isinstance(user.role, UserRole) else UserRole(str(user.role))
    if not can_view_findings(role):
        raise ForbiddenError("Viewers cannot access detailed compliance findings")
    # Accept the shorter label used by the console filters as well as the stored enum value.
    citation_status = "CITATION_UNVERIFIED" if citation_status == "UNVERIFIED" else citation_status
    items, total = service.list(
        {
            "severity": severity,
            "review_status": review_status,
            "mapping_status": mapping_status,
            "citation_status": citation_status,
            "regulator": regulator,
        },
        page.page,
        page.page_size,
        page.sort_by,
        page.sort_order,
        search,
    )
    return Paginated(
        items=[FindingOut.model_validate(item) for item in items],
        total=total,
        page=page.page,
        page_size=page.page_size,
        pages=(total + page.page_size - 1) // page.page_size,
    )


@router.get("/{finding_id}", response_model=FindingDetail)
def get_finding(
    finding_id: int,
    service: FindingService = Depends(get_finding_service),
    user: User = Depends(get_current_user),
) -> FindingDetail:
    role = user.role if isinstance(user.role, UserRole) else UserRole(str(user.role))
    if not can_view_findings(role):
        raise ForbiddenError("Viewers cannot access detailed compliance findings")
    return FindingDetail.model_validate(service.detail(finding_id))


@router.patch("/{finding_id}", response_model=FindingOut)
def patch_finding(
    finding_id: int,
    payload: FindingPatch,
    service: FindingService = Depends(get_finding_service),
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER)),
) -> FindingOut:
    return FindingOut.model_validate(service.patch(finding_id, payload, user).__dict__)
