import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Driver


async def get_driver_by_user_id(db: AsyncSession, user_id: uuid.UUID) -> Driver | None:
    result = await db.execute(select(Driver).where(Driver.user_id == user_id))
    return result.scalar_one_or_none()


async def create_driver(db: AsyncSession, user_id: uuid.UUID, vehicle_number: str | None) -> Driver:
    driver = Driver(user_id=user_id, vehicle_number=vehicle_number)
    db.add(driver)
    await db.commit()
    await db.refresh(driver)
    return driver


async def update_driver_status(db: AsyncSession, driver: Driver, status: str) -> Driver:
    driver.status = status
    await db.commit()
    await db.refresh(driver)
    return driver
