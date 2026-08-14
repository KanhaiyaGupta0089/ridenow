import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Payment, OutboxEvent


async def get_payment_by_trip_id(db: AsyncSession, trip_id: uuid.UUID) -> Payment | None:
    result = await db.execute(select(Payment).where(Payment.trip_id == trip_id))
    return result.scalar_one_or_none()


async def create_payment(
    db: AsyncSession,
    trip_id: uuid.UUID,
    rider_id: uuid.UUID,
    driver_id: uuid.UUID,
    amount: float,
    status: str,
) -> Payment:
    """Save the payment outcome AND queue the resulting event, atomically."""
    payment = Payment(
        trip_id=trip_id,
        rider_id=rider_id,
        driver_id=driver_id,
        amount=amount,
        status=status,
    )
    db.add(payment)

    routing_key = "payment.completed" if status == "completed" else "payment.failed"
    db.add(
        OutboxEvent(
            routing_key=routing_key,
            payload={
                "trip_id": str(trip_id),
                "rider_id": str(rider_id),
                "amount": amount,
                "status": status,
            },
        )
    )

    await db.commit()
    await db.refresh(payment)
    return payment
