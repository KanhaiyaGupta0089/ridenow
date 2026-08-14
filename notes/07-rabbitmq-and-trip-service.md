# 07 — RabbitMQ + trip-service (the saga orchestrator)

## What was built
- **RabbitMQ** added to docker-compose (management UI on :15672, protocol on :5672).
- **libs/common/ridenow_common/messaging.py** — shared pub/sub helpers used by any service:
  - `get_connection()` — robust (auto-reconnecting) connection.
  - `publish_event(channel, routing_key, payload)` — publishes JSON to a shared durable topic exchange (`ridenow.events`).
  - `consume_events(channel, queue_name, routing_keys, handler)` — binds a durable queue to routing keys, runs forever, calls `handler(routing_key, payload)` per message, auto-acks on success.
  - Everything durable (exchange, queue, message delivery mode) so messages survive a RabbitMQ restart.
- **trip-service**: the saga orchestrator. Owns the `Trip` model with the corrected 4-state lifecycle: `requested -> accepted -> in_progress -> completed` (plus `no_driver_found`/`cancelled` side states). Corrected from an earlier 3-state draft after the user pointed out driver-accept and OTP-confirmed-start are different moments.
  - `POST /trips` — rider requests a ride, trip created with a generated 4-digit OTP, publishes `ride.requested`.
  - `POST /trips/{id}/start` — driver enters OTP; only succeeds if trip.status == "accepted" AND otp matches; moves to `in_progress`.
  - `POST /trips/{id}/complete` — only from `in_progress`; moves to `completed`, publishes `trip.completed`.
  - `app/events/consumer.py` — background listener for `driver.matched` / `matching.failed` from matching-service; updates trip status/driver_id accordingly.
  - Uses FastAPI's `lifespan` (not the older `on_event`) to open the RabbitMQ connection + start the background consumer task at startup and close cleanly at shutdown, since a durable connection + a forever-running consumer loop need init/teardown in one place.
  - trip-db added (port 5436, container port 8004).

## Concepts explained during this build (see notes/learning-notes.md for full entries)
- Corrected trip lifecycle to 4 real states, with OTP as the accepted->in_progress gate (safety/fraud check).
- "Orchestrator" explained via a birthday-party analogy: trip-service tells matching-service/payment-service what to do; they report back to trip-service, never to each other directly.
- What happens if payment fails after trip is already completed (can't undo a real ride — compensating action is retry/flag, not rollback).
- What happens if trip-service itself goes down mid-saga: durable RabbitMQ queues hold messages until it's back up; real fix for the underlying single-point-of-coordination risk is running multiple trip-service instances (deployment concern, out of scope for now).

## Verified (TestClient + mocked DB/channel, no live RabbitMQ/Postgres)
Full state machine tested: create -> requested; start before accepted -> 409; wrong OTP -> 409; correct OTP -> in_progress; complete -> completed; complete again -> 409. All correct.

## Still to do
- matching-service (publishes driver.matched/matching.failed, consumes ride.requested)
- api-gateway proxy routes for /trips/*
- Driver location tracking (Redis geo-index) — needed by matching-service to actually find nearby drivers; still deferred from note 06
- Live end-to-end test with real RabbitMQ + Postgres via docker compose
