from __future__ import annotations

from enum import Enum


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    COMPLIANCE_OFFICER = "COMPLIANCE_OFFICER"
    CONTROL_OWNER = "CONTROL_OWNER"
    VIEWER = "VIEWER"


ROLE_RANK = {
    UserRole.VIEWER: 0,
    UserRole.CONTROL_OWNER: 1,
    UserRole.COMPLIANCE_OFFICER: 2,
    UserRole.ADMIN: 3,
}

REVIEWERS = {UserRole.COMPLIANCE_OFFICER, UserRole.ADMIN}
WRITERS = {UserRole.COMPLIANCE_OFFICER, UserRole.ADMIN, UserRole.CONTROL_OWNER}


def can_review(role: UserRole) -> bool:
    return role in REVIEWERS


def can_write(role: UserRole) -> bool:
    return role in WRITERS


def can_view_findings(role: UserRole) -> bool:
    # Viewers may see aggregate dashboards but not detailed finding records.
    return role != UserRole.VIEWER
