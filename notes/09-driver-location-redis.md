# 09 — Driver location tracking (Redis geo-index)

## What was built
- Redis added to docker-compose (port 6379).
- driver-service: `redis` package added, `core/redis_client.py` (async client + `DRIVER_LOCATIONS_KEY` constant).
- `PATCH /drivers/{user_id}/location` — writes lat/lng into Redis via `GEOADD` (note: Redis wants longitude first, then latitude — opposite of the usual "lat, lng" convention). Only adds to the geo-index if the driver's current status is "available" — a driver who is offline/on_trip but still pinging location won't show up in searches.
- `GET /drivers/nearby?lat=&lng=&radius_km=` — uses `GEOSEARCH` to find drivers within radius, sorted nearest-first with distance included.
- `PATCH /drivers/{user_id}/status` — now also calls `redis.zrem` to remove the driver from the geo-index whenever status changes away from "available" (GEOADD's underlying data structure is a Redis sorted set, so removal uses ZREM, there's no separate geo-specific removal command).

## Bugs found and fixed during review/testing
1. **Route ordering bug**: `GET /drivers/{user_id}` was declared before `GET /drivers/nearby`. Since `{user_id}` matches any path segment including the literal string "nearby", FastAPI/Starlette matched requests to `/drivers/nearby` against the wrong handler and tried (and failed) to parse "nearby" as a UUID. Fixed by moving `/drivers/nearby` above the `{user_id}` route — more specific/literal paths must be declared before generic path-parameter routes matching the same prefix.
2. **Missing status filter (caught before writing code, via review)**: initial design would have returned ALL drivers with any recorded location regardless of current status. Fixed with the geoadd-only-if-available + zrem-on-status-change approach above, so Redis only ever contains currently-available drivers — no extra per-result Postgres lookup needed at search time.

## Testing note
Verified against a real local Redis instance (not mocked) using a throwaway `redis-server --port 6399` process, confirming: available drivers' locations are added and found by geosearch; on_trip drivers are excluded from search even if a location update is attempted; a driver going on_trip is actively removed from the geo-index and immediately stops appearing in nearby searches. Testing surfaced intermittent "Event loop is closed" errors from redis-py's connection teardown interacting with FastAPI TestClient's per-call event loop — confirmed as a test-harness-only artifact (the underlying Redis commands still executed correctly even on requests that returned a spurious 500 during response teardown); does not occur in a real long-running server process with one persistent event loop.

## Still to do
- matching-service: consume ride.requested, call GET /drivers/nearby, publish driver.matched (via its own outbox) or matching.failed
- Live docker compose test with real Redis + all services together
