from __future__ import annotations


class ReguLensError(Exception):
    status_code = 500
    code = "INTERNAL_ERROR"

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(ReguLensError):
    status_code = 404
    code = "NOT_FOUND"


class ValidationError(ReguLensError):
    status_code = 422
    code = "VALIDATION_ERROR"


class UnauthorizedError(ReguLensError):
    status_code = 401
    code = "UNAUTHORIZED"


class ForbiddenError(ReguLensError):
    status_code = 403
    code = "FORBIDDEN"


class ConflictError(ReguLensError):
    status_code = 409
    code = "CONFLICT"


class ProcessingError(ReguLensError):
    status_code = 422
    code = "PROCESSING_ERROR"


class LLMProviderError(ReguLensError):
    status_code = 502
    code = "LLM_PROVIDER_ERROR"


class CitationUnverifiedError(ReguLensError):
    status_code = 409
    code = "CITATION_UNVERIFIED"
