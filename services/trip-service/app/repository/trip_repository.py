import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.fare_estimate import estimate_fare
from app.domain.models import Trip, OutboxEvent


async def get_trip_by_id(db: AsyncSession, trip_id: uuid.UUID) -> Trip | None:
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    return result.scalar_one_or_none()


async def list_trips(
    db: AsyncSession, rider_id: uuid.UUID | None = None, driver_id: uuid.UUID | None = None
) -> list[Trip]:
    query = select(Trip).order_by(Trip.created_at.desc())
    if rider_id is not None:
        query = query.where(Trip.rider_id == rider_id)
    if driver_id is not None:
        query = query.where(Trip.driver_id == driver_id)

    result = await db.execute(query)
    return list(result.scalars().all())


async def get_active_trip_for_driver(db: AsyncSession, driver_id: uuid.UUID) -> Trip | None:
    """A driver's current non-final trip, if any (offered/accepted/in_progress).

    A driver should only ever have ONE such trip in real use, but repeated
    testing/manual data poking can leave more than one behind — take the
    most recently created one rather than assuming exactly zero or one row.
    """
    result = await db.execute(
        select(Trip)
        .where(Trip.driver_id == driver_id, Trip.status.in_(["offered", "accepted", "in_progress"]))
        .order_by(Trip.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


def _queue_event(db: AsyncSession, routing_key: str, payload: dict) -> None:
    """Stage an outbox row on the session — NOT committed yet.

    Call this alongside a business-data change, then commit both together
    so the trip change and the "we owe an event" record succeed or fail
    as one unit. The actual RabbitMQ publish happens later, out of band,
    via relay_outbox_events.
    """
    db.add(OutboxEvent(routing_key=routing_key, payload=payload))


async def create_trip(
    db: AsyncSession,
    rider_id: uuid.UUID,
    pickup_lat: float,
    pickup_lng: float,
    drop_lat: float,
    drop_lng: float,
    otp: str,
) -> Trip:
    fare, distance_km = estimate_fare(pickup_lat, pickup_lng, drop_lat, drop_lng)

    trip = Trip(
        rider_id=rider_id,
        pickup_lat=pickup_lat,
        pickup_lng=pickup_lng,
        drop_lat=drop_lat,
        drop_lng=drop_lng,
        estimated_fare=fare,
        estimated_distance_km=distance_km,
        otp=otp,
    )
    db.add(trip)
    await db.flush()  # assigns trip.id without ending the transaction

    _queue_event(
        db,
        "ride.requested",
        {
            "trip_id": str(trip.id),
            "pickup_lat": pickup_lat,
            "pickup_lng": pickup_lng,
            "attempt_number": trip.match_attempt_number,
        },
    )

    await db.commit()
    await db.refresh(trip)
    return trip


async def update_trip_status(db: AsyncSession, trip: Trip, status: str) -> Trip:
    trip.status = status

    if status == "completed":
        _queue_event(
            db,
            "trip.completed",
            {
                "trip_id": str(trip.id),
                "rider_id": str(trip.rider_id),
                "driver_id": str(trip.driver_id),
                "pickup_lat": trip.pickup_lat,
                "pickup_lng": trip.pickup_lng,
                "drop_lat": trip.drop_lat,
                "drop_lng": trip.drop_lng,
            },
        )

    await db.commit()
    await db.refresh(trip)
    return trip


async def update_payment_status(db: AsyncSession, trip: Trip, payment_status: str) -> Trip:
    trip.payment_status = payment_status
    await db.commit()
    await db.refresh(trip)
    return trip


async def offer_trip_to_driver(db: AsyncSession, trip: Trip, driver_id: uuid.UUID) -> Trip:
    """A driver has been found and notified — awaiting their accept/reject."""
    trip.driver_id = driver_id
    trip.status = "offered"
    await db.commit()
    await db.refresh(trip)
    return trip


async def accept_trip(db: AsyncSession, trip: Trip) -> Trip:
    trip.status = "accepted"
    await db.commit()
    await db.refresh(trip)
    return trip


async def reject_trip(db: AsyncSession, trip: Trip) -> Trip:
    """Driver declined — reopen the trip for matching-service to try someone else."""
    rejected_driver_id = trip.driver_id
    trip.driver_id = None
    trip.status = "requested"
    trip.match_attempt_number += 1
    _queue_event(
        db,
        "ride.requested",
        {
            "trip_id": str(trip.id),
            "pickup_lat": trip.pickup_lat,
            "pickup_lng": trip.pickup_lng,
            "attempt_number": trip.match_attempt_number,
            "exclude_driver_id": str(rejected_driver_id),
        },
    )
    await db.commit()
    await db.refresh(trip)
    return trip
