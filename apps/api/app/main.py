from __future__ import annotations

import logging

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from .api.router import api_router
from .core.config import settings
from .core.exceptions import ReguLensError
from .core.logging import configure_logging
from .database.session import get_db
from .services import ConfigurationService

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ReguLens AI – Regulatory Change & Compliance Copilot",
    version="1.0.0",
    description=(
        "Source-grounded regulatory change monitoring, obligation extraction, policy mapping, "
        "gap analysis, action planning and compliance officer review. "
        "AI outputs are advisory and always require qualified human review."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ReguLensError)
async def regulens_error_handler(request: Request, exc: ReguLensError) -> JSONResponse:
    logger.warning("%s %s -> %s: %s", request.method, request.url.path, exc.code, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "code": exc.code, "details": exc.details},
    )


def _json_safe(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(item) for item in value]
    return str(value)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Request validation failed",
            "code": "VALIDATION_ERROR",
            "details": [_json_safe(error) for error in exc.errors()],
        },
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred", "code": "INTERNAL_ERROR"},
    )


app.include_router(api_router)


@app.get("/")
def root(db: Session = Depends(get_db)) -> dict:
    config = ConfigurationService(db)
    return {
        "name": config.value("general.application_name", "ReguLens AI"),
        "version": "1.0.0",
        "docs": "/docs",
        "api": "/api/v1",
        "disclaimer": "AI-generated interpretations require qualified compliance review.",
    }
