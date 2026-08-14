# 02 — Shared logging + global exception handling (libs/common)

## What was built
- **libs/common** is now a real installable local Python package (`ridenow-common`), imported as `ridenow_common`. Structure:
  - `libs/common/pyproject.toml` — packaging metadata, declares its own deps (fastapi, python-json-logger).
  - `libs/common/ridenow_common/logging.py` — `setup_logging(service_name, level)` configures the root logger to emit structured JSON to stdout; `get_logger(service_name)` returns a logger that stamps every record with `service`.
  - `libs/common/ridenow_common/exceptions.py` — `AppException` base class + subclasses `NotFoundError` (404), `ValidationError` (400), `UnauthorizedError` (401), `ForbiddenError` (403), `ConflictError` (409). Each has a `status_code` and `error_code`.
  - `libs/common/ridenow_common/error_handling.py` — `register_exception_handlers(app, service_name)` attaches two FastAPI exception handlers:
    - `AppException` -> logged as WARNING, returned with its own status code + error_code. Expected/business errors, never alerted on.
    - Any other uncaught `Exception` -> logged as ERROR with full traceback, generates an `incident_id` (UUID) returned to the client, routed through `track_error()` (currently a print-stub, real Sentry/email integration is a later swap-in). Client gets a generic message, no internal details leaked.
- auth-service now installs `libs/common` as an editable local dependency (`-e ../../libs/common` in requirements.txt) and wires `setup_logging` + `register_exception_handlers` into `app/main.py`.
- All `HTTPException` raises in auth-service's routes.py were migrated to the new `AppException` subclasses (`ConflictError`, `UnauthorizedError`, `ForbiddenError`) so every error in this service now flows through the same global handler/logging path.
- `LOG_LEVEL` added to auth-service's `Settings` (config.py) and `.env`/`.env.example`, passed into `setup_logging()` — log level is configured per-service via that service's own settings, not read directly from env inside libs/common (keeps libs/common decoupled from any specific env var naming).

## Key decisions
- **No `InternalServerError` exception class** — deliberate. A real 500 should come from an *actual unhandled bug*, not something you deliberately `raise`. If you find yourself wanting to raise "internal error" on purpose, that's a sign it should be a different AppException subtype (or the situation needs its own name).
- **track_error() is a stub, not real email/Sentry yet** — decided against emailing on every 500 because it has no dedup/throttling (a bad deploy = inbox flood, possible spam-blacklisting). Recommended real production paths: Sentry/Rollbar SDK (auto-dedup, has alerting w/ throttling, free tier) or structured-log-based alerting (CloudWatch/Datadog alert rules on error RATE, not per-error). The stub keeps the seam ready to swap in either later without touching the handler code.
- **Rejected a "class-based CustomLogger" design the user proposed** (subclassing `logging.Logger` to override error/warning/info/critical). Reasoning: those methods already exist unchanged on the base class, so the override added no behavior — pure duplication. Used as an opportunity to establish a broader rule for this codebase: use classes for persistent state + behavior (SQLAlchemy models, Pydantic schemas), use plain functions for stateless logic (security helpers, logging setup) — don't default to classes for structure's sake. See doubts.txt for the full reasoning.

## Docker build changes required
Because libs/common lives outside each service's own folder, `services/auth-service/Dockerfile` build context had to change:
- `docker-compose.yml`: auth-service's build changed from `build: ./services/auth-service` to `build: {context: ., dockerfile: services/auth-service/Dockerfile}` so the build can see the repo root.
- Dockerfile: `WORKDIR /app/services/auth-service`, then `COPY libs/common /app/libs/common` and `COPY services/auth-service/requirements.txt .` — this mirrors the HOST's relative folder layout (`../../libs/common` from `services/auth-service/`) inside the container, so the exact same `requirements.txt` line (`-e ../../libs/common`) works both in a local venv AND inside Docker without needing two different requirement files.

## Bug found and fixed during testing
`passlib[bcrypt]==1.7.4` combined with `bcrypt 5.0.0` (whatever pip resolved) crashes at hash-time: passlib tries to read `bcrypt.__about__.__version__`, which newer bcrypt versions removed. Fixed by pinning `bcrypt==4.0.1` explicitly instead of relying on the `passlib[bcrypt]` extra. This bug was caught BECAUSE the new global exception handler surfaced it as a clean 500 with a traceback in logs, instead of an unhandled crash — real validation that the error-handling work was worth building first.

## Verified working (via FastAPI TestClient + mocked DB layer, no live Postgres needed)
- Signup -> 201 with real bcrypt-hashed user
- Duplicate signup -> 409 `email_taken`
- Wrong password login -> 401 `invalid_credentials`
- Correct login -> 200 with real signed JWT access + refresh tokens

## Still to do
- Wire the same logging/exception handling into api-gateway
- Live end-to-end test against real Postgres via docker compose (blocked on user running it locally — sudo/docker permission issue in this environment)
- Real Sentry or email integration to replace the track_error() stub
- Alembic migrations
