# 16 — payment-service + full React frontend

## payment-service
- Consumes `trip.completed`, calculates fare via haversine straight-line distance (base_fare + distance_km * per_km_rate, both configurable), mock-processes payment (~10% simulated failure rate so payment.failed is a real reachable path, not dead code), records a `Payment` row (unique on trip_id — a trip can only ever be charged once, unlike matching-service's multi-attempt case) and publishes `payment.completed`/`payment.failed` via its own outbox.
- Idempotency: checks for an existing Payment by trip_id before charging — same pattern as matching-service's duplicate-event guard, simpler here since no retry/attempt_number concept applies.
- trip-service extended: `trip.completed` event payload now includes driver_id + pickup/drop coords (previously missing — payment-service needs them for fare calc). New `payment_status` column on Trip (pending -> paid/payment_failed) — trip.status stays "completed" regardless of payment outcome, since the ride itself already happened and can't be undone by a billing failure (same reasoning discussed earlier for payment failures). New consumer in trip-service listens for payment.completed/payment.failed and updates payment_status.
- notification-service extended: now also notifies the rider on payment.completed/payment.failed, and notifies the DRIVER on driver.matched (closing a real gap — previously drivers had no live notification of new trip offers, only riders got pushed events).

## Backend gaps closed (needed by the frontend)
- trip-service: `GET /trips?rider_id=&driver_id=` (list/filter, newest first) and `GET /trips/active-for-driver/{driver_id}` (find a driver's current non-final trip) — neither existed before; there was no way to answer "what are my trips" or "do I have an active offer right now" without knowing a specific trip_id already.
- api-gateway: added full proxying for /trips/* (create, list, get, accept, reject, start, complete), the previously-missing PATCH /drivers/{id}/location, and /notifications/{user_id}.
- **Trip ownership enforcement**: added `fetch_trip_or_404` + `ensure_trip_party` — before this, ANY authenticated rider/driver could view or act on ANY trip by guessing/knowing its UUID (no check that they were actually the rider or driver on that specific trip). Now the gateway fetches the trip first and verifies the caller is one of the two parties before proxying through.
- **OTP scoping**: added `otp` back to trip-service's TripResponse (previously fully excluded from the API), but scoped so only the RIDER of a trip ever sees a non-null value — done via a `proxy_trip_response` wrapper in the gateway that nulls out `otp` in the JSON body when the requester isn't the trip's rider_id, since trip-service itself has no notion of "who's asking."
- **WebSocket proxying**: added `/ws` to api-gateway — the gateway accepts the client's WebSocket connection, opens its OWN separate WebSocket connection to notification-service, and relays messages both directions concurrently (stops as soon as either side disconnects). Keeps the single-entry-point design consistent — the frontend only ever talks to the gateway's URL, never notification-service's port directly.

## Frontend (web/) — React + Vite + TypeScript
New top-level app, NOT a backend service — served via nginx in production, Vite dev server locally.
- **api/**: one central `client.ts` (adds JWT header, parses errors into `ApiRequestError`) + one file per backend domain (auth, rider, driver, trip, notifications) — mirrors the backend's own service boundaries.
- **contexts/AuthContext.tsx**: decodes the JWT client-side (no extra network call) to get user_id/role for UI routing; NOT used for security decisions, the backend re-verifies the real signature on every request regardless.
- **contexts/useNotificationSocket.ts**: a custom hook opening one WebSocket (through the gateway) per logged-in session, exposing live-arriving notifications as React state.
- **pages/**: LoginPage, SignupPage, RiderDashboard, DriverDashboard, HistoryPage. RiderDashboard polls trip status every 3s while a trip is active (no live push wired for status transitions themselves, only for terminal notifications) — a reasonable middle ground given WebSocket push was reserved for notification-service's actual notification types, not general trip-state changes.
- **DriverDashboard**: live-push-triggered instant refetch on `driver.matched` notification, with a slow 10s poll as a pure safety net (not the primary mechanism) — the stronger, WebSocket-driven experience matching what was already built for riders.
- **components/ProtectedRoute.tsx**: UI-layer route guard (redirects unauthenticated visits) — explicitly not a substitute for backend auth, purely for UX; the real enforcement is still server-side.
- Styling: hand-written CSS (App.css) with CSS custom properties for a consistent design system — no UI framework dependency added.

## Bug caught by TypeScript during the build
`RiderDashboard`'s payment banner was nested inside a branch that had ALREADY excluded `trip.status === "completed"` one level up — meaning `trip.payment_status && trip.status === "completed"` could never be true, dead code that would never render. TypeScript's `tsc -b` build step caught this as a compile error (comparison with no type overlap) before it ever shipped. Fixed by restructuring into three explicit UI states: no-trip (show request form), active-trip (in-flight status + OTP), completed-summary (payment result + "book another ride"). A good concrete example of TypeScript's static typing catching a real logic bug, not just a typo.

## Docker
- `web/Dockerfile`: multi-stage build — Node.js stage compiles the React app, a separate lightweight nginx stage serves only the static output; final image has no Node.js at runtime at all.
- `web/nginx.conf`: `try_files ... /index.html` fallback so React Router's client-side routes (e.g. a direct visit/refresh on `/rider`) don't 404 at the nginx level.
- Added `web` service to docker-compose (port 3000 -> 80), `payment-db`/`payment-service` (no host port — nothing outside Docker calls it directly, same as matching-service).

## Still to do
- Live end-to-end test of the full frontend against real Docker containers (pending — build commands provided, awaiting user confirmation)
- Rider dashboard has no live push for trip STATUS changes (offered/accepted/in_progress), only for terminal notification types — still relies on 3s polling for that specific piece
- Simulated fixed pickup/drop coordinates in the UI rather than a real map picker (deliberate simplification, consistent with using haversine straight-line distance instead of real routing)
- Real payment gateway integration (still intentionally mocked, per original project scope)
