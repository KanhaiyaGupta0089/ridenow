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
from app.events.consumer import handle_ride_requested

SERVICE_NAME = "matching-service"

setup_logging(SERVICE_NAME, level=settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema is now managed by Alembic migrations (alembic/), not created here.
    # Run `alembic upgrade head` before starting the service.
    connection = await get_connection(settings.rabbitmq_url)
    channel = await connection.channel()

    consumer_task = asyncio.create_task(
        consume_events(
            channel,
            queue_name="matching-service.trip-events",
            routing_keys=["ride.requested"],
            handler=handle_ride_requested,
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
    return {"status": "ok", "service": "matching-service"}
