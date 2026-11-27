from __future__ import annotations

from sqlalchemy import select

from ..models.configuration import ConfigurationEntry, ConfigurationHistory, Notification
from .base import BaseRepository


class ConfigurationRepository(BaseRepository[ConfigurationEntry]):
    model = ConfigurationEntry

    def find(self, section: str, key: str) -> ConfigurationEntry | None:
        return self.db.scalar(
            select(ConfigurationEntry).where(
                ConfigurationEntry.section == section,
                ConfigurationEntry.key == key,
            )
        )

    def all_active(self) -> list[ConfigurationEntry]:
        return list(self.db.scalars(select(ConfigurationEntry).where(ConfigurationEntry.is_active.is_(True))).all())


class ConfigurationHistoryRepository(BaseRepository[ConfigurationHistory]):
    model = ConfigurationHistory

    def for_entry(self, entry_id: int) -> list[ConfigurationHistory]:
        return list(
            self.db.scalars(
                select(ConfigurationHistory)
                .where(ConfigurationHistory.entry_id == entry_id)
                .order_by(ConfigurationHistory.version.desc())
            ).all()
        )

    def recent(self, limit: int) -> list[ConfigurationHistory]:
        return list(
            self.db.scalars(
                select(ConfigurationHistory).order_by(ConfigurationHistory.created_at.desc()).limit(limit)
            ).all()
        )


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    def for_user(self, user_id: int, limit: int) -> list[Notification]:
        return list(
            self.db.scalars(
                select(Notification)
                .where(Notification.user_id == user_id)
                .order_by(Notification.created_at.desc())
                .limit(limit)
            ).all()
        )
