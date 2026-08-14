from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ridenow_common.logging import setup_logging
from ridenow_common.error_handling import register_exception_handlers

from app.api.routes import router
from app.core.config import settings

SERVICE_NAME = "api-gateway"

setup_logging(SERVICE_NAME, level=settings.log_level)

app = FastAPI(title=SERVICE_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app, SERVICE_NAME)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "api-gateway"}
