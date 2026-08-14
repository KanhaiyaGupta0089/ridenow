# 03 — api-gateway wired into shared error handling

## What was built
- api-gateway now depends on `libs/common` the same way auth-service does: `-e ../../libs/common` in requirements.txt, Dockerfile mirrors the relative path (`WORKDIR /app/services/api-gateway`, `COPY libs/common /app/libs/common`), docker-compose build context changed to repo root.
- `app/core/security.py`: replaced all three `raise HTTPException(...)` calls with `UnauthorizedError` / `ForbiddenError` from `ridenow_common.exceptions`, each with a distinct `error_code`:
  - missing/malformed header -> `missing_token`
  - JWT fails to decode -> `invalid_token`
  - token type isn't "access" (e.g. someone passed a refresh token) -> `wrong_token_type`
  - role not permitted (`require_role` dependency) -> `insufficient_role`
- `app/main.py`: added `setup_logging()` + `register_exception_handlers()`, same pattern as auth-service. `log_level` added to Settings + .env files.

## Key decision
Reused the existing shared exception classes (`UnauthorizedError`, `ForbiddenError`) instead of creating new per-case classes. Distinguished failure reasons with an `error_code` string instead of growing the class hierarchy — new exception classes are reserved for cases where calling code actually needs to catch and branch on that specific type, not just needing a distinguishable code in logs/responses.

## Verified (via TestClient, no live server needed)
- No Authorization header -> FastAPI's own 422 (header validation happens before our code runs)
- Malformed header -> 401 `missing_token`
- Undecodable token -> 401 `invalid_token`
- Valid JWT but wrong `type` claim -> 401 `wrong_token_type`
- Valid access token -> 200 with decoded user_id/role

## Still to do
- Live end-to-end test against real Postgres + both services via docker compose (needs user to run locally)
- rider-service, driver-service
