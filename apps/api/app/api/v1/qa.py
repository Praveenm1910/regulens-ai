from __future__ import annotations

from fastapi import APIRouter, Depends

from ...models import User
from ...schemas.qa import QARequest, QAResponse
from ...services import QAService
from ..deps import get_current_user, get_qa_service

router = APIRouter(prefix="/qa", tags=["policy-qa"])


@router.post("/ask", response_model=QAResponse)
def ask(
    payload: QARequest,
    service: QAService = Depends(get_qa_service),
    user: User = Depends(get_current_user),
) -> QAResponse:
    return QAResponse.model_validate(service.ask(payload.question, user))
