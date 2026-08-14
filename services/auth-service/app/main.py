from fastapi import FastAPI

from ridenow_common.logging import setup_logging
from ridenow_common.error_handling import register_exception_handlers

from app.api.routes import router
from app.core.config import settings

SERVICE_NAME = "auth-service"

setup_logging(SERVICE_NAME, level=settings.log_level)

app = FastAPI(title=SERVICE_NAME)

register_exception_handlers(app, SERVICE_NAME)
app.include_router(router, prefix="/auth", tags=["auth"])

# Schema is now managed by Alembic migrations (alembic/), not created here.
# Run `alembic upgrade head` before starting the service.


@app.get("/health")
def health():
    return {"status": "ok", "service": "auth-service"}
