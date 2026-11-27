from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ...models import User
from ...schemas.profile import ChangePasswordRequest, MessageOut, NotificationOut, ProfileUpdate, UserOut
from ...services import NotificationService, ProfileService
from ..deps import get_current_user, get_notification_service, get_profile_service

router = APIRouter(tags=["profile"])


@router.patch("/profile/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    service: ProfileService = Depends(get_profile_service),
    user: User = Depends(get_current_user),
):
    return UserOut.model_validate(service.update_self(user.id, payload))


@router.post("/profile/change-password", response_model=MessageOut)
def change_password(
    payload: ChangePasswordRequest,
    service: ProfileService = Depends(get_profile_service),
    user: User = Depends(get_current_user),
):
    service.change_password(user.id, payload)
    return MessageOut(message="Password updated successfully")


@router.get("/notifications", response_model=list[NotificationOut])
def notifications(
    limit: int = Query(default=50, ge=1, le=200),
    service: NotificationService = Depends(get_notification_service),
    user: User = Depends(get_current_user),
):
    return service.list(user.id, limit)


@router.post("/notifications/{notification_id}/read", response_model=MessageOut)
def mark_notification_read(
    notification_id: int,
    service: NotificationService = Depends(get_notification_service),
    user: User = Depends(get_current_user),
):
    service.mark_read(notification_id, user.id)
    return MessageOut(message="Notification marked as read")
