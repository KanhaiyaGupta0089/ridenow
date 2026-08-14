# 17 — MultipleResultsFound bug on active-trip lookup

## Symptom
Frontend driver dashboard received the `driver.matched` WebSocket notification correctly, but the Accept/Reject UI never appeared. `GET /trips/active-for-driver/{driver_id}` returned a 500 from BOTH the gateway and the underlying trip-service.

## Root cause
`get_active_trip_for_driver` in trip_repository.py used `scalar_one_or_none()`, which raises `MultipleResultsFound` if more than one row matches. Repeated manual testing over several sessions had left this test driver with 6 stale trips still sitting in "offered"/"accepted" status (never explicitly completed/cancelled) — so the query legitimately matched multiple rows, and the ORM raised instead of silently picking one.

## Fix
Added `.order_by(Trip.created_at.desc()).limit(1)` to the query — guarantees at most one row is ever returned by the database itself, so `scalar_one_or_none()` can never see multiple rows again, regardless of how much stale data accumulates. Also cleaned up the 7 stale test trips (marked `cancelled` via direct SQL) so the driver's test account starts clean.

## Two other real bugs found and fixed while investigating this
1. **Silent error swallowing in the frontend**: `DriverDashboard.tsx`'s `refreshActiveTrip()` catch block did nothing for any error other than `no_active_trip` — no console.error, no state update. This is why the 500 was invisible in the UI with no clue what was wrong. Fixed to log unexpected errors to the console.
2. **`proxy_trip_response` in api-gateway rebuilt more robustly**: the original version reused the generic `proxy()` helper's `Response` object (which copies ALL upstream headers verbatim, including ones that can be invalid when replayed by a different server — the same category of bug as the earlier Content-Length issue on the request side). Rewritten to make its own direct httpx call and construct a clean `Response` with only `media_type` set explicitly, avoiding stale/copied headers entirely for this trip-scoping code path.

## Lesson
When manually testing an in-progress feature across many sessions, stale "in-flight" records accumulate in the database (a trip stuck in `offered` because you moved on without ever rejecting/completing it in that session). Repository queries that assume "there's at most one active X for this user" need to defensively enforce that with `LIMIT 1` at the query level — real production traffic can also produce a similar pileup if some upstream retry or race condition creates near-duplicate work, not just manual testing.
