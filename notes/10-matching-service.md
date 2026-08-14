# 10 — matching-service

## What was built
matching-service is purely event-driven — no HTTP API of its own (no `api/` or `schemas/` folders), just a RabbitMQ consumer + an HTTP client to driver-service + its own tiny Postgres DB for audit/idempotency.

- **MatchAttempt** model: records every match attempt (trip_id [unique], driver_id, outcome, pickup coords, timestamp). Serves two purposes: an audit trail ("why didn't this trip get matched?") and the idempotency backstop below.
- **OutboxEvent**: same shared mixin pattern as trip-service, for reliable publishing of `driver.matched` / `matching.failed`.
- **app/repository/driver_client.py**: calls driver-service's `GET /drivers/nearby` over HTTP, returns the closest candidate's user_id (results already sorted nearest-first by driver-service).
- **app/events/consumer.py**: `handle_ride_requested` — the whole service's core logic. On a `ride.requested` event: check for an existing MatchAttempt for this trip_id first (idempotency guard), call driver_client, record the outcome + queue the resulting event in one transaction (via `record_match_attempt` in match_repository.py).
- **main.py**: FastAPI app used only as a process runner (just a `/health` endpoint) — real work happens in two background tasks: the RabbitMQ consumer and the outbox relay, same pattern as trip-service.
- matching-db + matching-service added to docker-compose. No host port exposed for matching-service — nothing calls it via HTTP from outside the Docker network.

## Idempotency (the gap flagged when trip-service's outbox pattern was built)
trip-service's outbox gives "at-least-once" delivery — the same `ride.requested` event could theoretically be delivered twice. Without a guard, that would create two MatchAttempt rows and potentially assign two different drivers to one trip. Fixed two ways:
1. **Application-level check**: `handle_ride_requested` queries for an existing MatchAttempt by trip_id BEFORE calling driver-service, and returns early (skips re-matching entirely) if one already exists.
2. **Database-level backstop**: `trip_id` column has a `unique=True` constraint, closing the small race window where two near-simultaneous duplicate deliveries could both pass the application check before either commits.

## Verified (mocked driver_client + DB session, no real Postgres/RabbitMQ/driver-service needed)
- Driver found -> MatchAttempt recorded with correct driver_id, outcome "matched".
- No driver found -> recorded with driver_id=None, outcome "no_driver_found".
- Duplicate ride.requested for an already-handled trip_id -> correctly short-circuits BEFORE calling find_nearest_available_driver at all (confirmed via a mock that would raise if called).

## Still to do
- api-gateway doesn't need routes for matching-service (nothing external calls it) — no gateway work needed here.
- payment-service, notification-service
- Live docker compose test: full flow rider requests trip -> trip-service publishes ride.requested -> matching-service matches -> trip-service consumes driver.matched -> trip status becomes "accepted"
