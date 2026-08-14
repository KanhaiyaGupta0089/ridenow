import uuid

from ridenow_common.logging import get_logger

from app.core.connection_manager import manager
from app.core.database import SessionLocal
from app.repository.notification_repository import create_notification

log = get_logger("notification-service")

# Maps a RabbitMQ routing key to (who should receive it, what type label to store).
# The payload must contain the field named here so we know WHO to notify.
EVENT_RECIPIENT_FIELD = {
    "trip.completed": "rider_id",
    "payment.completed": "rider_id",
    "payment.failed": "rider_id",
    "driver.matched": "driver_id",
}


async def handle_notifiable_event(routing_key: str, payload: dict) -> None:
    recipient_field = EVENT_RECIPIENT_FIELD.get(routing_key)
    if recipient_field is None or recipient_field not in payload:
        log.warning("No known recipient for event, skipping", extra={"routing_key": routing_key})
        return

    user_id = uuid.UUID(payload[recipient_field])

    async with SessionLocal() as db:
        notification = await create_notification(db, user_id, type_=routing_key, payload=payload)

    delivered_live = await manager.send_to_user(
        user_id,
        {
            "id": str(notification.id),
            "type": notification.type,
            "payload": notification.payload,
            "created_at": notification.created_at.isoformat(),
        },
    )

    log.info(
        "Notification created",
        extra={"user_id": str(user_id), "routing_key": routing_key, "delivered_live": delivered_live},
    )
