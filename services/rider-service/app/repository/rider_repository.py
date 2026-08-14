import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Rider


async def get_rider_by_user_id(db: AsyncSession, user_id: uuid.UUID) -> Rider | None:
    result = await db.execute(select(Rider).where(Rider.user_id == user_id))
    return result.scalar_one_or_none()


async def create_rider(db: AsyncSession, user_id: uuid.UUID, default_pickup_address: str | None) -> Rider:
    rider = Rider(user_id=user_id, default_pickup_address=default_pickup_address)
    db.add(rider)
    await db.commit()
    await db.refresh(rider)
    return rider
