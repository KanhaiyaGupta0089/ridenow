# 15 — notification-service (WebSocket + persistence)

## What was built
notification-service is a hybrid: a WebSocket server for live push AND a durable notification log in Postgres. No outbox of its own — it's a pure consumer/terminal endpoint, publishes nothing downstream.

- **Notification model**: user_id, type (e.g. "trip.completed"), payload (JSON), is_read, created_at.
- **ConnectionManager** (`core/connection_manager.py`): an in-memory `{user_id: WebSocket}` dict. `connect()` accepts the handshake and registers it; `disconnect()` removes it; `send_to_user()` pushes a JSON message if that user has a live connection, returns True/False depending on whether delivery was live. Explicitly documented limitation: this only knows about connections held by THIS process — would need Redis pub/sub or similar to work correctly across multiple instances. Fine for this project's single-instance scope.
- **WebSocket auth** (`core/security.py`): browsers can't set custom headers when opening a WebSocket, so the JWT is passed as a query param (`ws://.../ws?token=...`) instead of an Authorization header — a real, necessary difference from normal HTTP auth, not a shortcut.
- **`GET /ws`** (`api/routes.py`): verifies the token, accepts the connection, registers it in the manager, then loops on `receive_text()` purely to detect disconnects (we never expect the client to send anything) — without this loop the connection would be considered "done" and close immediately after connecting.
- **`GET /notifications/{user_id}`**: plain REST endpoint returning notification history, newest first — the fallback for a client that reconnects after being offline when an event fired.
- **Consumer** (`events/consumer.py`): consumes `trip.completed` (only event wired up so far). `EVENT_RECIPIENT_FIELD` maps a routing key to which payload field holds the intended recipient's user_id — a small lookup table instead of if/elif branching, easy to extend for future event types. ALWAYS persists to DB first, then attempts live delivery — persistence never depends on someone being connected.
- notification-db + notification-service added to docker-compose (port 54335 / 8005). Set up with Alembic from the start (no create_all() ever used here).

## Verified live (real Docker containers + websocat as a WebSocket test client)
1. Connected via `websocat "ws://localhost:8005/ws?token=$RIDER_TOKEN"` — connection opens and holds.
2. Ran a full trip through to completion in a second terminal.
3. The instant `/complete` was called, the JSON notification appeared live in the websocat terminal — confirmed real-time push works end to end (trip-service outbox -> RabbitMQ -> notification-service consumer -> live WebSocket push).
4. Confirmed the SAME notification was also durably persisted: a row in `notifications` table with correct user_id, AND retrievable via `GET /notifications/{user_id}` — both delivery paths (live + durable) work together as designed, not one instead of the other.

## Still to do
- Wire `driver.matched`/trip "offered" events into EVENT_RECIPIENT_FIELD so drivers ALSO get notified of new trip offers (currently only trip.completed -> rider is wired)
- api-gateway WebSocket proxying — client currently connects directly to notification-service's port (8005), bypassing the gateway; should eventually go through ws://gateway/ws for a single entry point, consistent with everything else
- PATCH /notifications/{id}/read to mark as read (is_read field exists but nothing sets it yet)
- payment-service
- Offer timeout / auto-reject after N seconds
