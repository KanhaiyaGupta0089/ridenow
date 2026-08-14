import uuid

from ridenow_common.logging import get_logger

from app.core.database import SessionLocal
from app.core.fare import calculate_fare
from app.core.gateway import process_mock_payment
from app.repository.payment_repository import get_payment_by_trip_id, create_payment

log = get_logger("payment-service")


async def handle_trip_completed(routing_key: str, payload: dict) -> None:
    trip_id = uuid.UUID(payload["trip_id"])

    async with SessionLocal() as db:
        if await get_payment_by_trip_id(db, trip_id):
            log.info("Duplicate trip.completed event, already charged", extra={"trip_id": str(trip_id)})
            return

    rider_id = uuid.UUID(payload["rider_id"])
    driver_id = uuid.UUID(payload["driver_id"])
    amount = calculate_fare(
        payload["pickup_lat"], payload["pickup_lng"], payload["drop_lat"], payload["drop_lng"]
    )

    success = process_mock_payment(amount)
    status = "completed" if success else "failed"

    async with SessionLocal() as db:
        payment = await create_payment(db, trip_id, rider_id, driver_id, amount, status)

    log.info(
        "Payment processed",
        extra={"trip_id": str(trip_id), "amount": amount, "status": payment.status},
    )
