import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import MatchAttempt, OutboxEvent


async def get_match_attempt(db: AsyncSession, trip_id: uuid.UUID, attempt_number: int) -> MatchAttempt | None:
    result = await db.execute(
        select(MatchAttempt).where(
            MatchAttempt.trip_id == trip_id, MatchAttempt.attempt_number == attempt_number
        )
    )
    return result.scalar_one_or_none()


async def record_match_attempt(
    db: AsyncSession,
    trip_id: uuid.UUID,
    attempt_number: int,
    pickup_lat: float,
    pickup_lng: float,
    driver_id: uuid.UUID | None,
) -> MatchAttempt:
    """Save the outcome of a match attempt AND queue the resulting event, atomically.

    This is matching-service's own outbox usage: the audit row (MatchAttempt)
    and the "we owe an event" row (OutboxEvent) are written in the same
    transaction, so a crash between the two can never happen.
    """
    outcome = "matched" if driver_id else "no_driver_found"

    attempt = MatchAttempt(
        trip_id=trip_id,
        attempt_number=attempt_number,
        driver_id=driver_id,
        outcome=outcome,
        pickup_lat=pickup_lat,
        pickup_lng=pickup_lng,
    )
    db.add(attempt)

    if driver_id:
        db.add(
            OutboxEvent(
                routing_key="driver.matched",
                payload={"trip_id": str(trip_id), "driver_id": str(driver_id)},
            )
        )
    else:
        db.add(
            OutboxEvent(
                routing_key="matching.failed",
                payload={"trip_id": str(trip_id)},
            )
        )

    await db.commit()
    await db.refresh(attempt)
    return attempt
