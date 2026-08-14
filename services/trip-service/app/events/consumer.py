import uuid

from ridenow_common.logging import get_logger

from app.core.database import SessionLocal
from app.repository.trip_repository import (
    get_trip_by_id,
    offer_trip_to_driver,
    update_trip_status,
    update_payment_status,
)

log = get_logger("trip-service")


async def handle_matching_event(routing_key: str, payload: dict) -> None:
    trip_id = uuid.UUID(payload["trip_id"])

    async with SessionLocal() as db:
        trip = await get_trip_by_id(db, trip_id)
        if not trip:
            log.warning("Received matching event for unknown trip", extra={"trip_id": str(trip_id)})
            return

        if routing_key == "driver.matched":
            driver_id = uuid.UUID(payload["driver_id"])
            await offer_trip_to_driver(db, trip, driver_id)
            log.info("Trip offered to driver", extra={"trip_id": str(trip_id), "driver_id": str(driver_id)})
        elif routing_key == "matching.failed":
            await update_trip_status(db, trip, "no_driver_found")
            log.info("No driver found for trip", extra={"trip_id": str(trip_id)})


async def handle_payment_event(routing_key: str, payload: dict) -> None:
    trip_id = uuid.UUID(payload["trip_id"])

    async with SessionLocal() as db:
        trip = await get_trip_by_id(db, trip_id)
        if not trip:
            log.warning("Received payment event for unknown trip", extra={"trip_id": str(trip_id)})
            return

        new_status = "paid" if routing_key == "payment.completed" else "payment_failed"
        await update_payment_status(db, trip, new_status)
        log.info("Trip payment status updated", extra={"trip_id": str(trip_id), "payment_status": new_status})
