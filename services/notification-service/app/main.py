import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from ridenow_common.logging import setup_logging
from ridenow_common.error_handling import register_exception_handlers
from ridenow_common.messaging import get_connection, consume_events

from app.api.routes import router
from app.core.config import settings
from app.events.consumer import handle_notifiable_event

SERVICE_NAME = "notification-service"

setup_logging(SERVICE_NAME, level=settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    connection = await get_connection(settings.rabbitmq_url)
    channel = await connection.channel()

    consumer_task = asyncio.create_task(
        consume_events(
            channel,
            queue_name="notification-service.trip-events",
            routing_keys=["trip.completed", "payment.completed", "payment.failed", "driver.matched"],
            handler=handle_notifiable_event,
        )
    )

    yield

    consumer_task.cancel()
    await connection.close()


app = FastAPI(title=SERVICE_NAME, lifespan=lifespan)

register_exception_handlers(app, SERVICE_NAME)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "notification-service"}
