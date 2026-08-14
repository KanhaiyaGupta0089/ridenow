# 12 — Driver accept/reject flow (fixing auto-assignment)

## The problem (user caught this)
The original flow auto-assigned a driver the instant matching-service found one — trip-service moved straight to "accepted" on `driver.matched`, with no actual driver consent. This contradicted our own earlier design: "accepted" was supposed to mean the DRIVER said yes, not that the system picked someone. Real ride-hailing apps offer the ride to one driver, who can accept or decline within a time window.

## The fix: new "offered" state + accept/reject endpoints
Updated trip lifecycle:
```
requested -> offered (driver notified, awaiting response) -> accepted (driver said yes)
  -> in_progress (OTP confirmed) -> completed
offered -> requested again on driver rejection (matching-service retries with a new driver)
```
- `Trip.status` can now be "offered" (new). `offer_trip_to_driver()` replaces the old `assign_driver()` — sets status to "offered", not "accepted".
- New endpoints: `POST /trips/{id}/accept` and `POST /trips/{id}/reject` (both require status == "offered", else 409).
- `reject_trip()`: clears driver_id, sets status back to "requested", increments `match_attempt_number`, and re-publishes `ride.requested` (via the outbox, same atomicity guarantee as the original request) — this time including `exclude_driver_id` so the same driver isn't re-offered the same trip.

## Idempotency redesign (needed because of the new retry flow)
The original idempotency guard assumed ONE match attempt per trip ever (`MatchAttempt.trip_id` was `unique=True`). That's now wrong — a trip legitimately needs multiple match attempts across rejections. Fixed by adding `match_attempt_number` to Trip (starts at 1, increments on each rejection) and `attempt_number`/`MatchAttempt.attempt_number` to matching-service, with the uniqueness constraint moved to the PAIR `(trip_id, attempt_number)` instead of `trip_id` alone. This still correctly catches true duplicate deliveries of the SAME attempt while allowing genuinely new attempts through.

- `matching-service`: `driver_client.find_nearest_available_driver()` now accepts `exclude_driver_id` and skips that candidate when picking from the nearby-drivers list.
- `match_repository.py`: renamed `get_match_attempt_by_trip_id` -> `get_match_attempt(trip_id, attempt_number)`; `record_match_attempt` now takes and stores `attempt_number`.
- `consumer.py`: reads `attempt_number` (default 1, for backward compatibility with a payload that omits it) and `exclude_driver_id` from the event payload.

## Verified
- trip-service: full lifecycle tested via TestClient — create (requested) -> accept blocked (409, not yet offered) -> simulate offer -> reject (back to requested, driver_id cleared, attempt_number incremented) -> simulate re-offer to a new driver -> accept (accepted) -> start with OTP (in_progress) -> complete (completed). All correct.
- matching-service: attempt 1 matches driver A; a duplicate delivery of attempt 1 is correctly skipped (no new DB row, `find_nearest_available_driver` not even called); attempt 2 (post-rejection) correctly excludes driver A and matches driver B instead.

## Known gap (acknowledged, not yet built)
Nothing currently notifies a driver that a trip has been "offered" to them in real life — that's notification-service's job, not yet built. A driver's app would need to either poll `GET /trips/{id}` or (correctly) receive a push/WebSocket notification. Also not yet built: a timeout for an offer that a driver never responds to (real systems auto-expire an offer after ~10-15s and move to the next driver) — for now a trip can sit in "offered" forever if the driver never calls accept/reject.

## Still to do
- notification-service (push the "you have a new trip offer" notification to the matched driver)
- Offer timeout / auto-reject after N seconds
- payment-service
- api-gateway proxy routes for /trips/* including the new accept/reject endpoints
