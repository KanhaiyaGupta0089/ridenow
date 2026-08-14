# 08 — Outbox Pattern (fixing the dual-write problem)

## The problem (user caught this)
The original trip-service code did:
```
trip = await create_trip(...)   # commits to Postgres
await publish_ride_requested(...)  # separate call to RabbitMQ
```
These are two different systems with no shared transaction. If the DB commit succeeds but the RabbitMQ publish fails (network blip, RabbitMQ down), the trip exists as "requested" but nobody ever hears about it — a permanently silent failure. Same risk existed on trip completion. This is a well-known distributed-systems problem called the "dual-write problem."

## The fix: Outbox Pattern
- **libs/common/ridenow_common/outbox.py** (new):
  - `OutboxEventMixin` — columns (id, routing_key, payload as JSON, published bool, created_at) for an outbox table. A plain mixin (not `Base`-bound) so each service combines it with its own local Base, same reasoning as TimeStampMixin.
  - `relay_outbox_events(session_factory, outbox_model, channel)` — background loop: polls for `published=False` rows, publishes each via `publish_event`, marks it `published=True` and commits; on failure, rolls back and retries next poll (every 2s by default).
  - libs/common now depends on SQLAlchemy directly (previously stateless-only) — a deliberate, acknowledged exception since the outbox shape/relay logic is identical across every service that needs it.
- **trip-service**:
  - Added `OutboxEvent(Base, OutboxEventMixin)` to domain/models.py.
  - `trip_repository.py`: `create_trip` now does `db.add(trip)` -> `await db.flush()` (assigns trip.id without ending the transaction) -> `db.add(OutboxEvent(...))` -> ONE `await db.commit()`. Same pattern in `update_trip_status` when transitioning to "completed". This makes the trip change and the "we owe an event" record atomic — they succeed or fail together as one Postgres transaction.
  - Removed the old `app/events/publisher.py` (direct-publish approach) — dead code now that routes don't publish directly.
  - `main.py`: added a second background task, `relay_outbox_events(SessionLocal, OutboxEvent, channel)`, running alongside the existing matching-event consumer task.
  - Used JSON (not JSONB) for the payload column specifically so it's portable — JSONB is Postgres-only; plain JSON still uses Postgres's efficient storage in production but doesn't block testing against other engines. We don't need JSONB's indexed-query-inside-payload capability here anyway (only ever query by `published`).

## What this buys us
The guarantee shifts from "publish or the event is lost forever" to "the event WILL eventually be published, even after a crash or RabbitMQ outage" (eventual consistency, per doubts.txt Q8). Trade-off: at-least-once delivery — a crash between publish succeeding and marking `published=True` could cause the same event to be relayed twice, so any consumer of these events must be safe to process a duplicate (idempotent) — noted as a requirement for matching-service's consumer, not yet implemented there.

## Testing note
Attempted a real async-SQLite transactional test to prove the atomicity end-to-end; SQLAlchemy's async engine hung indefinitely against `aiosqlite` in this sandboxed environment (a greenlet-bridging issue specific to the test environment, reproduced even with zero custom code — confirmed NOT a bug in our implementation). Fell back to a mocked-session test instead, which confirms: exactly one `db.add(OutboxEvent)` + one `db.commit()` happens per trip-state change that should emit an event, with correct routing_key/payload, and zero outbox rows queued for state changes that shouldn't emit anything (e.g. "cancelled"). Real end-to-end proof will come from live docker compose testing against actual Postgres.

## Still to do
- matching-service (its own outbox for driver.matched/matching.failed; consumer-side idempotency for at-least-once delivery)
- Live docker compose test against real Postgres + RabbitMQ
- Consider adding a periodic cleanup for old `published=True` outbox rows (unbounded table growth otherwise) — not urgent at this project's scale
