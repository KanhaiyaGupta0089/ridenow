# 18 — Rapido-style UI overhaul + fare estimation

## Backend: fare estimation at request time
- New `app/core/fare_estimate.py` in trip-service — same haversine formula as payment-service, duplicated deliberately: this is a DISPLAY ESTIMATE computed from the rider's actual selected pickup/drop, not the source of truth for billing (payment-service still independently computes the real fare after completion).
- `Trip` model: added `estimated_fare`, `estimated_distance_km`, computed once in `create_trip` and stored — so every subsequent read (list, get, active-for-driver) already has it, no recomputation needed.
- Migration needed the same `server_default` backfill trick as before (existing trip rows got `0` — they're old test data, the field is purely informational).

## New capabilities
- **Ringtone** (`hooks/useRingtone.ts`): synthesized in-browser via Web Audio API (oscillator + gain nodes) — no audio file to bundle or host. Two-tone "incoming call" style burst repeating every 1.5s while a ride offer is showing. Volume ramps up/down smoothly to avoid audible clicks. Note: browsers require a prior user interaction before allowing audio playback — satisfied here since the driver already clicked "Go Online" earlier in the session.
- **Vibration** (`hooks/useVibration.ts`): calls `navigator.vibrate()` in a repeating pattern on supporting devices (mobile), silently does nothing elsewhere (no browser support check needed beyond `"vibrate" in navigator`).
- **RideOfferModal**: full-screen incoming-ride overlay (Rapido/Uber style) showing estimated fare prominently, pickup/drop route, distance, and Accept/Decline buttons. Rings + vibrates for as long as it's shown; disappears immediately on accept/reject.
- **Toast notification system** (`contexts/ToastContext.tsx`): replaced the old notification-bell dropdown with slide-in toast messages for real-time feedback (ride accepted, payment failed, etc.) — more immediate and visible than a dropdown the user has to click open.

## Redesigned pages
- `DriverDashboard`: animated online/offline toggle switch (not a plain button), pulsing green dot while online, "searching for rides" empty state with pulse animation, the new RideOfferModal takes over the whole screen when a trip is `offered`.
- `RiderDashboard`: three clear states (request form / active trip / completed summary) — fare and distance shown throughout, not just at the end. Toasts fire for trip.completed/payment.completed/payment.failed instead of requiring the user to check a bell dropdown.
- New shared design language: warm primary yellow (`#ffb800`, evoking the ride-hailing app aesthetic) + indigo accent for actions, consistent card elevation/shadow system, smooth `cubic-bezier` transitions on buttons/toggles, slide-up/fade-in animations on cards and modals.

## Bugs/gaps fixed alongside this work
1. **Root cause of "offer never showed up" bug**: `get_active_trip_for_driver`'s query used `scalar_one_or_none()`, which raises if more than one row matches. Repeated testing across many sessions had left 6 stale `offered`/`accepted` trips for the test driver account, so the query legitimately found multiple rows and crashed with `MultipleResultsFound`. Fixed with `.order_by(created_at.desc()).limit(1)` so the database itself always returns at most one row, regardless of stale data buildup. Cleaned up the stale rows via direct SQL.
2. **CORS**: the browser's preflight `OPTIONS` request was getting a bare 405 because api-gateway had no CORS middleware at all — added `CORSMiddleware` with a specific allowed origin (not a wildcard, since `allow_credentials=True` requires a specific origin per browser spec).
3. **Silent error swallowing**: `DriverDashboard`'s trip-refresh error handler did nothing for unexpected errors, hiding the real 500 from view entirely. Fixed to log to console.
4. **`proxy_trip_response` rebuilt** to make its own clean httpx call rather than reusing the generic `proxy()` response object with ALL upstream headers copied verbatim — the same category of bug as an earlier Content-Length issue, this time on the response side.
5. Missing `TRIP_SERVICE_URL`/`NOTIFICATION_SERVICE_URL` in api-gateway's `.env` files (present in docker-compose overrides but not the local env files) — added for consistency.

## Verified
- Full TypeScript compile + production build clean after all changes.
- Fare estimate formula unit-tested against the same haversine math as payment-service.
- MultipleResultsFound fix confirmed live: `GET /trips/active-for-driver/{id}` returns clean 404 after cleanup, no more 500.

## Still to do
- Live test of the new ringtone/vibration/offer-modal/toast UX in an actual browser (pending — build commands provided)
- Real map integration (still using fixed simulated pickup/drop coordinates + haversine distance rather than an actual map picker / real routing)
- Offer timeout / auto-expire if driver doesn't respond within N seconds
