from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .api.router import api_router
from .core.config import PROJECT_ROOT, settings
from .core.exceptions import ReguLensError
from .core.keep_alive import KeepAliveService
from .core.logging import configure_logging
from .core.regulatory_monitor import RegulatoryMonitorService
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

# Production CORS: allow any origin matching http:// or https:// with credentials and all headers
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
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


@app.get("/healthz", tags=["health"])
def healthz() -> dict:
    """Lightweight 24/7 uptime check for load balancers and keep-alive pingers."""
    return {"status": "ok", "service": "regulens-api"}


@app.on_event("startup")
async def startup_event() -> None:
    targets: list[str] = []
    if settings.keep_alive_url:
        targets.append(settings.keep_alive_url)
    if settings.render_external_url:
        targets.append(settings.render_external_url)
    if settings.frontend_url:
        targets.append(settings.frontend_url)

    is_render = bool(os.getenv("RENDER") or settings.render_external_url or settings.keep_alive_enabled)
    if is_render and targets:
        keep_alive = KeepAliveService(
            target_urls=targets,
            interval_seconds=settings.keep_alive_interval_seconds,
        )
        app.state.keep_alive = keep_alive
        keep_alive.start()

    # Start background real-time regulatory monitor
    monitor = RegulatoryMonitorService(interval_seconds=120)
    app.state.regulatory_monitor = monitor
    monitor.start()


@app.on_event("shutdown")
async def shutdown_event() -> None:
    keep_alive = getattr(app.state, "keep_alive", None)
    if keep_alive:
        keep_alive.stop()
    monitor = getattr(app.state, "regulatory_monitor", None)
    if monitor:
        monitor.stop()


# Mount React SPA if built distribution exists
static_dist_path = PROJECT_ROOT / "apps" / "web" / "dist"
if static_dist_path.exists() and (static_dist_path / "index.html").exists():
    assets_dir = static_dist_path / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/", include_in_schema=False)
    async def serve_root():
        return FileResponse(str(static_dist_path / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        if full_path.startswith(("api/", "docs", "openapi.json", "healthz")):
            raise HTTPException(status_code=404, detail="Not found")
        file_path = static_dist_path / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(static_dist_path / "index.html"))
else:
    @app.get("/")
    def root(db: Session = Depends(get_db)) -> dict:
        config = ConfigurationService(db)
        return {
            "name": config.value("general.application_name", "ReguLens AI"),
            "version": "1.0.0",
            "docs": "/docs",
            "api": "/api/v1",
            "health": "/healthz",
            "disclaimer": "AI-generated interpretations require qualified compliance review.",
        }
