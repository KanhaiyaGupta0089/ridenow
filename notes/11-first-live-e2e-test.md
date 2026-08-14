# 11 — First live end-to-end test (docker compose)

## What was verified
Ran the full stack live via `docker compose up -d --build` for the first time and walked through the complete saga manually with curl:

1. Signup + login driver via gateway (`/auth/signup`, `/auth/login`).
2. Create driver profile via gateway (`POST /drivers`, user_id injected from JWT).
3. Set driver available + location directly on driver-service (`PATCH /drivers/{id}/status`, `PATCH /drivers/{id}/location`).
4. Confirmed Redis geo-search finds the driver (`GET /drivers/nearby`).
5. Signup + login rider, request a trip directly on trip-service (`POST /trips`) — created with status "requested".
6. After ~5s, GET the trip again — status flipped to "accepted" with the correct driver_id populated.

This proves the full saga chain works live: trip-service (outbox) -> RabbitMQ -> matching-service (consumer + driver-service HTTP call + own outbox) -> RabbitMQ -> trip-service (consumer) -> DB update.

## Real bugs found and fixed during this session
1. **Port conflicts on the host machine**: 6379 (Redis) and 5433 (auth-db) were already in use by something else on the user's machine, unrelated to our config. Fixed by remapping ALL Postgres host ports to 54330-54334 and Redis to 6380 (container-internal ports/service DNS names inside Docker were never affected — only host-side mappings changed). Had to update docker-compose.yml, every service's .env/.env.example, and each config.py's default fallback URL to stay consistent.
2. **Real bug: api-gateway's proxy() forwarded the client's original Content-Length header even when the body was modified.** In `create_rider`/`create_driver`, the gateway injects `user_id` into the JSON body before forwarding — changing the body's byte length — but the ORIGINAL Content-Length header (sized for the unmodified body) was still being copied through to the upstream request. httpx then sent the new, larger re-serialized body while the stale header still declared the old, smaller size. The upstream (driver-service) read exactly the declared length and then choked on the leftover bytes: `LocalProtocolError('Too much data for declared Content-Length')`. Fixed by excluding `content-length` from forwarded headers so httpx calculates the correct value itself based on whatever body is actually sent. Confirmed via `docker compose logs` + the incident_id from our own exception handler — this is exactly the kind of bug the global exception handler (built earlier) is meant to surface cleanly instead of an opaque crash.
3. Needed `docker compose build --no-cache api-gateway` — a normal cached rebuild didn't pick up the header fix (stale layer), a good reminder that Docker's build cache can mask a code fix if you don't force a clean rebuild when debugging.

## Still to do
- payment-service, notification-service
- api-gateway proxy routes for /trips/* (currently trip-service was called directly on its host-mapped port 8004 for this test, bypassing the gateway)
- Test the OTP-based trip start and completion flow live (start_trip, complete_trip)
- Test duplicate-event idempotency live (harder to trigger organically — would need to manually republish an event via the RabbitMQ management UI)
