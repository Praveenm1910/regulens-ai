from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from ...core.permissions import UserRole
from ...models import User
from ...schemas.common import MessageResponse, Paginated, PaginationParams
from ...schemas.regulation import (
    ClauseOut,
    ExtractionResult,
    RegulationOut,
    UploadMetadata,
    UrlIngestRequest,
)
from ...services import RegulationService
from ..deps import get_current_user, get_regulation_service, pagination, require_roles

router = APIRouter(prefix="/regulations", tags=["regulations"])
WRITE_ROLES = [UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER, UserRole.CONTROL_OWNER]


@router.post("/upload", response_model=RegulationOut, status_code=status.HTTP_201_CREATED)
async def upload_regulation(
    file: UploadFile = File(...),
    regulator: str = Form(...),
    document_title: str | None = Form(None),
    circular_number: str | None = Form(None),
    document_type: str = Form("CIRCULAR"),
    publication_date: date | None = Form(None),
    effective_date: date | None = Form(None),
    source_url: str | None = Form(None),
    service: RegulationService = Depends(get_regulation_service),
    user: User = Depends(require_roles(*WRITE_ROLES)),
) -> RegulationOut:
    content = await file.read()
    document = service.upload(
        content=content,
        filename=file.filename or "upload",
        content_type=file.content_type,
        metadata=UploadMetadata(
            regulator=regulator,
            document_title=document_title,
            circular_number=circular_number,
            document_type=document_type,
            publication_date=publication_date,
            effective_date=effective_date,
            source_url=source_url,
        ),
        user=user,
    )
    return RegulationOut.model_validate({**document.__dict__, "clause_count": len(document.clauses)})


@router.post("/url", response_model=RegulationOut, status_code=status.HTTP_201_CREATED)
def ingest_url(
    payload: UrlIngestRequest,
    service: RegulationService = Depends(get_regulation_service),
    user: User = Depends(require_roles(*WRITE_ROLES)),
) -> RegulationOut:
    document = service.create_from_url(payload, user)
    return RegulationOut.model_validate({**document.__dict__, "clause_count": len(document.clauses)})


@router.get("", response_model=Paginated[RegulationOut])
def list_regulations(
    page: PaginationParams = Depends(pagination),
    regulator: str | None = None,
    processing_status: str | None = None,
    document_type: str | None = None,
    search: str | None = None,
    service: RegulationService = Depends(get_regulation_service),
    user: User = Depends(get_current_user),
) -> Paginated[RegulationOut]:
    items, total = service.list(
        {"regulator": regulator, "processing_status": processing_status, "document_type": document_type},
        page.page,
        page.page_size,
        page.sort_by,
        page.sort_order,
        search,
    )
    return Paginated(
        items=[RegulationOut.model_validate(item) for item in items],
        total=total,
        page=page.page,
        page_size=page.page_size,
        pages=(total + page.page_size - 1) // page.page_size,
    )


@router.get("/{document_id}", response_model=RegulationOut)
def get_regulation(
    document_id: int,
    service: RegulationService = Depends(get_regulation_service),
    user: User = Depends(get_current_user),
) -> RegulationOut:
    document = service.get(document_id)
    return RegulationOut.model_validate({**document.__dict__, "clause_count": len(document.clauses)})


@router.get("/{document_id}/clauses", response_model=list[ClauseOut])
def get_clauses(
    document_id: int,
    service: RegulationService = Depends(get_regulation_service),
    user: User = Depends(get_current_user),
) -> list[ClauseOut]:
    return [ClauseOut.model_validate(clause) for clause in service.clauses(document_id)]


@router.post("/{document_id}/extract-obligations", response_model=ExtractionResult)
def extract_obligations(
    document_id: int,
    service: RegulationService = Depends(get_regulation_service),
    user: User = Depends(require_roles(*WRITE_ROLES)),
) -> ExtractionResult:
    obligations = service.extract_obligations(document_id, user)
    document = service.get(document_id)
    return ExtractionResult(
        document_id=document_id,
        clauses_created=len(document.clauses),
        obligations_created=len(obligations),
        processing_status=document.processing_status.value,
        message=f"Extracted {len(obligations)} obligation(s) from stored clauses",
    )


@router.post("/{document_id}/analyze")
def analyze_document(
    document_id: int,
    service: RegulationService = Depends(get_regulation_service),
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.COMPLIANCE_OFFICER)),
) -> dict:
    return service.analyze(document_id, user)
