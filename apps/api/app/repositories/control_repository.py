from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Control, User
from .base import BaseRepository


class ControlRepository(BaseRepository[Control]):
    model = Control

    def list_enriched(self) -> list[dict]:
        rows = self.db.execute(
            select(Control, User.name.label("owner_name")).outerjoin(User, Control.owner_id == User.id).order_by(Control.control_code)
        ).all()
        return [
            {**row.Control.__dict__, "owner_name": row.owner_name}
            for row in rows
        ]

    def find_by_code(self, code: str) -> Control | None:
        return self.db.scalar(select(Control).where(Control.control_code == code))
