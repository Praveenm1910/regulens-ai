from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Policy
from .base import BaseRepository


class PolicyRepository(BaseRepository[Policy]):
    model = Policy

    def list_approved(self) -> list[Policy]:
        return list(
            self.db.scalars(
                select(Policy).where(Policy.approval_status == "APPROVED").order_by(Policy.policy_name)
            ).all()
        )

    def find_by_name(self, name: str) -> Policy | None:
        return self.db.scalar(select(Policy).where(Policy.policy_name == name))
