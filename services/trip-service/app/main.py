import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from ridenow_common.logging import setup_logging
from ridenow_common.error_handling import register_exception_handlers
from ridenow_common.messaging import get_connection, consume_events
from ridenow_common.outbox import relay_outbox_events

from app.api.routes import router
from app.core.config import settings
from app.core.database import SessionLocal
from app.domain.models import OutboxEvent
from app.events.consumer import handle_matching_event, handle_payment_event

SERVICE_NAME = "trip-service"

setup_logging(SERVICE_NAME, level=settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema is now managed by Alembic migrations (alembic/), not created here.
    # Run `alembic upgrade head` before starting the service.
    connection = await get_connection(settings.rabbitmq_url)
    channel = await connection.channel()
    app.state.rabbitmq_connection = connection
    app.state.rabbitmq_channel = channel

    matching_consumer_task = asyncio.create_task(
        consume_events(
            channel,
            queue_name="trip-service.matching-events",
            routing_keys=["driver.matched", "matching.failed"],
            handler=handle_matching_event,
        )
    )
    payment_consumer_task = asyncio.create_task(
        consume_events(
            channel,
            queue_name="trip-service.payment-events",
            routing_keys=["payment.completed", "payment.failed"],
            handler=handle_payment_event,
        )
    )
    relay_task = asyncio.create_task(relay_outbox_events(SessionLocal, OutboxEvent, channel))

    yield

    matching_consumer_task.cancel()
    payment_consumer_task.cancel()
    relay_task.cancel()
    await connection.close()


app = FastAPI(title=SERVICE_NAME, lifespan=lifespan)

register_exception_handlers(app, SERVICE_NAME)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "trip-service"}
