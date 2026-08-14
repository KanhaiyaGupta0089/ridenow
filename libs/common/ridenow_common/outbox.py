import asyncio
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Boolean, DateTime, JSON, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from ridenow_common.logging import get_logger
from ridenow_common.messaging import publish_event

log = get_logger("outbox")


class OutboxEventMixin:
    """Columns for an outbox table. Combine with your service's own Base:

        class OutboxEvent(Base, OutboxEventMixin):
            __tablename__ = "outbox_events"

    Write a row into this table in the SAME transaction as the business
    data change (e.g. creating a Trip) so both succeed or both fail
    together. A separate relay process then reads unpublished rows and
    actually sends them to RabbitMQ — see `relay_outbox_events` below.
    """

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    routing_key = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    published = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


async def relay_outbox_events(session_factory, outbox_model, channel, poll_interval_seconds: int = 2) -> None:
    """Background loop: publish any unpublished outbox rows, then mark them sent.

    Runs forever — start it as a background task, same as consume_events().
    `session_factory` is the service's own async_sessionmaker (e.g. SessionLocal).
    `outbox_model` is that service's own OutboxEvent class.
    """
    while True:
        async with session_factory() as db:  # type: AsyncSession
            result = await db.execute(
                select(outbox_model).where(outbox_model.published == False).limit(50)  # noqa: E712
            )
            pending = result.scalars().all()

            for event in pending:
                try:
                    await publish_event(channel, event.routing_key, event.payload)
                    event.published = True
                    await db.commit()
                except Exception:
                    log.error(
                        "Failed to relay outbox event, will retry next poll",
                        extra={"event_id": str(event.id), "routing_key": event.routing_key},
                    )
                    await db.rollback()

        await asyncio.sleep(poll_interval_seconds)
