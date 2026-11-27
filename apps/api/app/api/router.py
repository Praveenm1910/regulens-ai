from fastapi import APIRouter

from .v1 import (
    action_plans,
    admin,
    audit,
    auth,
    controls,
    dashboard,
    findings,
    health,
    obligations,
    policies,
    profile,
    qa,
    realtime,
    regulations,
    reports,
    reviews,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(realtime.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(profile.router)
api_router.include_router(regulations.router)
api_router.include_router(obligations.router)
api_router.include_router(policies.router)
api_router.include_router(controls.router)
api_router.include_router(findings.router)
api_router.include_router(action_plans.router)
api_router.include_router(reviews.router)
api_router.include_router(audit.router)
api_router.include_router(dashboard.router)
api_router.include_router(qa.router)
api_router.include_router(reports.router)
