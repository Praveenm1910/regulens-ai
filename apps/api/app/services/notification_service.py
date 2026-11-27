from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Notification
from ..repositories import NotificationRepository
from .configuration_service import ConfigurationService


class NotificationService:
    """Delivers notifications only when the persisted notification policy allows it."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = NotificationRepository(db)
        self.config = ConfigurationService(db)

    def emit(self, event: str, user_ids: list[int], title: str, message: str) -> int:
        if not self.config.value("notifications.enabled", True):
            return 0
        events = self.config.value("notifications.events", []) or []
        if event not in events:
            return 0
        channels = self.config.value("notifications.channels", []) or []
        if "in_app" not in channels:
            return 0
        created = 0
        for user_id in dict.fromkeys(uid for uid in user_ids if uid is not None):
            self.repository.create(
                Notification(
                    user_id=user_id,
                    event=event,
                    channel="in_app",
                    title=title[:200],
                    message=message[:2000],
                    is_read=False,
                )
            )
            created += 1
        return created

    def list(self, user_id: int, limit: int = 50) -> list[Notification]:
        return self.repository.for_user(user_id, limit)

    def mark_read(self, notification_id: int, user_id: int) -> None:
        notification = self.repository.get_or_fail(notification_id)
        if notification.user_id != user_id:
            from ..core.exceptions import ForbiddenError

            raise ForbiddenError("You may only update your own notifications")
        notification.is_read = True
        self.db.flush()
        self.db.commit()
