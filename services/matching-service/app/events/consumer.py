import uuid

from ridenow_common.logging import get_logger

from app.core.database import SessionLocal
from app.repository.driver_client import find_nearest_available_driver
from app.repository.match_repository import get_match_attempt, record_match_attempt

log = get_logger("matching-service")


async def handle_ride_requested(routing_key: str, payload: dict) -> None:
    trip_id = uuid.UUID(payload["trip_id"])
    pickup_lat = payload["pickup_lat"]
    pickup_lng = payload["pickup_lng"]
    attempt_number = payload.get("attempt_number", 1)
    exclude_driver_id = uuid.UUID(payload["exclude_driver_id"]) if payload.get("exclude_driver_id") else None

    async with SessionLocal() as db:
        if await get_match_attempt(db, trip_id, attempt_number):
            log.info(
                "Duplicate ride.requested event, already handled",
                extra={"trip_id": str(trip_id), "attempt_number": attempt_number},
            )
            return

    driver_id = await find_nearest_available_driver(pickup_lat, pickup_lng, exclude_driver_id)

    async with SessionLocal() as db:
        attempt = await record_match_attempt(db, trip_id, attempt_number, pickup_lat, pickup_lng, driver_id)

    log.info(
        "Match attempt recorded",
        extra={
            "trip_id": str(trip_id),
            "attempt_number": attempt_number,
            "outcome": attempt.outcome,
            "driver_id": str(driver_id) if driver_id else None,
        },
    )
