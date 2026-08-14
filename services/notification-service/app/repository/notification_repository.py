import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Notification


async def create_notification(db: AsyncSession, user_id: uuid.UUID, type_: str, payload: dict) -> Notification:
    notification = Notification(user_id=user_id, type=type_, payload=payload)
    db.add(notification)
    await db.commit()
    await db.refresh(notification)
    return notification


async def get_notifications_for_user(db: AsyncSession, user_id: uuid.UUID) -> list[Notification]:
    result = await db.execute(
        select(Notification).where(Notification.user_id == user_id).order_by(Notification.created_at.desc())
    )
    return list(result.scalars().all())
