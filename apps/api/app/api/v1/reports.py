from __future__ import annotations

from fastapi import APIRouter, Depends

from ...models import User
from ...services import ConfigurationService, DashboardService
from ..deps import get_configuration_service, get_current_user, get_dashboard_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary")
def summary(
    config: ConfigurationService = Depends(get_configuration_service),
    dashboard: DashboardService = Depends(get_dashboard_service),
    _: User = Depends(get_current_user),
):
    """Report defaults are resolved from persisted configuration on every request."""
    return {
        "summary": dashboard.summary(),
        "disclaimer": config.value("rules.disclaimer") if config.value("reports.include_disclaimer") else None,
        "page_size": config.value("reports.default_page_size"),
        "max_export_rows": config.value("reports.max_export_rows"),
        "policy_review_days": config.value("policies.default_review_days"),
        "support_email": config.value("general.support_email"),
    }
