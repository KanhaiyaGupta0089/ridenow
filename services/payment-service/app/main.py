import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from ridenow_common.logging import setup_logging
from ridenow_common.error_handling import register_exception_handlers
from ridenow_common.messaging import get_connection, consume_events
from ridenow_common.outbox import relay_outbox_events

from app.core.config import settings
from app.core.database import SessionLocal
from app.domain.models import OutboxEvent
from app.events.consumer import handle_trip_completed

SERVICE_NAME = "payment-service"

setup_logging(SERVICE_NAME, level=settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema is managed by Alembic migrations (alembic/), not created here.
    connection = await get_connection(settings.rabbitmq_url)
    channel = await connection.channel()

    consumer_task = asyncio.create_task(
        consume_events(
            channel,
            queue_name="payment-service.trip-events",
            routing_keys=["trip.completed"],
            handler=handle_trip_completed,
        )
    )
    relay_task = asyncio.create_task(relay_outbox_events(SessionLocal, OutboxEvent, channel))

    yield

    consumer_task.cancel()
    relay_task.cancel()
    await connection.close()


app = FastAPI(title=SERVICE_NAME, lifespan=lifespan)

register_exception_handlers(app, SERVICE_NAME)


@app.get("/health")
def health():
    return {"status": "ok", "service": "payment-service"}
