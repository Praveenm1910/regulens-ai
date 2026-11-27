from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ...models import User
from ...schemas.dashboard import (
    ActivityItem,
    ComplianceDistribution,
    DashboardSummary,
    DeadlineItem,
    RegulatorSummary,
    ReviewQueueItem,
    SeverityDistribution,
)
from ...services import DashboardService
from ..deps import get_current_user, get_dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(
    service: DashboardService = Depends(get_dashboard_service),
    user: User = Depends(get_current_user),
) -> DashboardSummary:
    return DashboardSummary.model_validate(service.summary())


@router.get("/severity-distribution", response_model=list[SeverityDistribution])
def severity_distribution(
    service: DashboardService = Depends(get_dashboard_service),
    user: User = Depends(get_current_user),
) -> list[SeverityDistribution]:
    return [SeverityDistribution.model_validate(item) for item in service.severity_distribution()]


@router.get("/compliance-status", response_model=list[ComplianceDistribution])
def compliance_status(
    service: DashboardService = Depends(get_dashboard_service),
    user: User = Depends(get_current_user),
) -> list[ComplianceDistribution]:
    return [ComplianceDistribution.model_validate(item) for item in service.compliance_distribution()]


@router.get("/regulator-summary", response_model=list[RegulatorSummary])
def regulator_summary(
    service: DashboardService = Depends(get_dashboard_service),
    user: User = Depends(get_current_user),
) -> list[RegulatorSummary]:
    return [RegulatorSummary.model_validate(item) for item in service.regulator_summary()]


@router.get("/upcoming-deadlines", response_model=list[DeadlineItem])
def upcoming_deadlines(
    days: int = 90,
    service: DashboardService = Depends(get_dashboard_service),
    user: User = Depends(get_current_user),
) -> list[DeadlineItem]:
    return [DeadlineItem.model_validate(item) for item in service.upcoming_deadlines(days)]


@router.get("/recent-activity", response_model=list[ActivityItem])
def recent_activity(
    limit: int = 10,
    service: DashboardService = Depends(get_dashboard_service),
    user: User = Depends(get_current_user),
) -> list[ActivityItem]:
    return [ActivityItem.model_validate(item) for item in service.recent_activity(limit)]


@router.get("/review-queue", response_model=list[ReviewQueueItem])
def review_queue(
    limit: int | None = Query(default=None, ge=1, le=100),
    service: DashboardService = Depends(get_dashboard_service),
    user: User = Depends(get_current_user),
) -> list[ReviewQueueItem]:
    return [ReviewQueueItem.model_validate(item) for item in service.review_queue(limit)]
