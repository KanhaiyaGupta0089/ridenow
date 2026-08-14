# 06 — driver-service + gateway wiring

## What was built
- **driver-service**: same structure as rider-service. `Driver` model adds `status` (offline/available/on_trip, via Pydantic `Literal` for validation) and `vehicle_number`.
  - `POST /drivers`, `GET /drivers/{user_id}`, `PATCH /drivers/{user_id}/status`.
  - driver-db added to docker-compose (port 5435, container port 8003).
- **api-gateway**: added `/drivers` proxy routes mirroring the rider pattern (inject user_id from JWT on create, `require_role("driver")` gate).
- **New shared check: `ensure_self(user_id, user)`** in api-gateway routes.py — added after noticing GET/PATCH routes with `{user_id}` in the path had no check that the path's user_id matched the caller's own JWT user_id. Without it, any authenticated rider/driver could view or modify another user's profile by guessing their user_id. Applied to `GET /riders/{user_id}`, `GET /drivers/{user_id}`, `PATCH /drivers/{user_id}/status` — raises `ForbiddenError("not_owner")` on mismatch.

## Verified (TestClient, mocked upstream / mocked DB layer)
- driver-service: create -> 201, duplicate -> 409, get existing -> 200, get missing -> 404, valid status update -> 200, invalid status value -> 422 (rejected by Pydantic Literal before it even reaches the route).
- gateway: own-resource GET -> 200, other user's resource GET -> 403 `not_owner`.

## Note for later
`TimeStampMixin` is now duplicated identically in rider-service and driver-service. Worth moving into libs/common once a third copy would appear (e.g. when trip-service is built) — rule of three.

## Still to do
- matching-service, trip-service (the saga), payment-service, notification-service
- Move TimeStampMixin to libs/common when trip-service needs it too
- Live docker compose test against real Postgres
- Driver location tracking (current_lat/lng or Redis geo-index + PATCH /drivers/{user_id}/location) — deliberately deferred until matching-service is built, since that's the actual consumer. Decided 2026-08-10.
