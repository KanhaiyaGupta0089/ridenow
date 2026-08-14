import traceback
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ridenow_common.exceptions import AppException
from ridenow_common.logging import get_logger


def register_exception_handlers(app: FastAPI, service_name: str) -> None:
    """Attach global exception handlers to a FastAPI app.

    - AppException subclasses -> expected error, logged as a warning,
      returned with their own status code. Never alerted on.
    - Anything else uncaught -> unexpected bug, logged as an error with
      full traceback, returned as a generic 500 (no internal details
      leaked to the client), and routed through `track_error` so it can
      be alerted on.
    """
    log = get_logger(service_name)

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        log.warning(
            "Handled application error",
            extra={"error_code": exc.error_code, "path": request.url.path},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={"error_code": exc.error_code, "message": exc.message},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        incident_id = str(uuid.uuid4())
        log.error(
            "Unhandled exception",
            extra={
                "incident_id": incident_id,
                "path": request.url.path,
                "traceback": traceback.format_exc(),
            },
        )
        track_error(service_name, incident_id, request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "internal_error",
                "message": "Something went wrong. Please try again later.",
                "incident_id": incident_id,
            },
        )


def track_error(service_name: str, incident_id: str, path: str, exc: Exception) -> None:
    """Hook for shipping unexpected errors to an external alert channel.

    Currently a stub — prints to stdout. Swap this for a real integration
    (Sentry SDK, or SMTP/SES email) later without touching the handler
    above; every call site stays the same.
    """
    print(
        f"[ALERT STUB] incident_id={incident_id} service={service_name} "
        f"path={path} error={exc!r} — would notify here"
    )
