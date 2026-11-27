from __future__ import annotations

from sqlalchemy import select

from ..models import Review, User
from .base import BaseRepository


class ReviewRepository(BaseRepository[Review]):
    model = Review

    def for_finding(self, finding_id: int) -> list[dict]:
        rows = self.db.execute(
            select(Review, User.name.label("reviewer_name"))
            .outerjoin(User, Review.reviewer_id == User.id)
            .where(Review.finding_id == finding_id)
            .order_by(Review.id)
        ).all()
        return [
            {**self._row_dict(row.Review), "reviewer_name": row.reviewer_name}
            for row in rows
        ]
