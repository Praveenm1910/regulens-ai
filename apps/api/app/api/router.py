from fastapi import APIRouter

from .v1 import (
    action_plans,
    audit,
    auth,
    controls,
    dashboard,
    findings,
    health,
    obligations,
    policies,
    qa,
    regulations,
    reviews,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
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
