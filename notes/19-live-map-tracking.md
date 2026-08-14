# 19 — Interactive maps + live driver tracking

## Backend changes
- **driver-service**: added a SECOND Redis geo-index, `on_trip_driver_locations`, separate from the existing `driver_locations` (used only for the "available for matching" search). `PATCH /drivers/{id}/status` now keeps a driver in exactly ONE of the two indexes (removes from whichever doesn't match the new status) — mutually exclusive by construction. `PATCH /drivers/{id}/location` writes to whichever index matches the driver's CURRENT status. New `GET /drivers/{id}/location` reads a single driver's current position from the on-trip index (404 `location_not_found` if not present).
  - **Real gap found and fixed**: `on_trip` was a valid enum value in the Driver model since the very first version of driver-service, but NOTHING in the entire system ever actually set a driver's status to `on_trip` — not the backend, not the frontend. This was silently dead functionality until this feature required it. Now the frontend explicitly transitions status to `on_trip` on trip accept and back to `available` on trip complete.
- **api-gateway**: new `GET /trips/{trip_id}/driver-location` — proxies to driver-service's new endpoint, gated by `ensure_trip_party` (only the actual rider or driver of THAT SPECIFIC trip can fetch it, checked by fetching the trip first) — same authorization pattern used everywhere else trip data is exposed.
- **trip-service**: new `app/core/fare_estimate.py` (haversine-based, same formula as payment-service) computes `estimated_fare`/`estimated_distance_km` ONCE at trip-request time and stores them on the Trip row — used to show fare/distance on the ride offer before a trip even starts. Deliberately a separate calculation from payment-service's post-completion fare (the real billing source of truth) — this is a display estimate from the rider's actual selected coordinates, not the final charge.

## Frontend: real map + live tracking
- **New library**: `react-leaflet` + `leaflet` (free, no API key — OpenStreetMap tiles). Leaflet's default marker icons don't resolve correctly under Vite's bundler; worked around by building custom `L.divIcon` markers from inline HTML/SVG instead of image files.
- **`TripMap`**: shows pickup pin, drop pin, dashed route line between them, and (optionally) a live-updating car marker for the driver's current position. Auto-fits/zooms to show all relevant points via a `FitBounds` helper that re-runs whenever the point set changes.
- **`LocationPickerMap`**: interactive map for the rider to SET pickup/drop before requesting — click-to-place (with a pickup/drop mode toggle), drag-to-adjust pins, and a "Use my location" button wired to the browser's native Geolocation API (`getCurrentPosition`) for auto-detect.
- **Real GPS reporting**: `DriverDashboard` uses `navigator.geolocation.watchPosition` (continuous, unlike one-shot `getCurrentPosition`) to report the driver's ACTUAL device location to `PATCH /drivers/{id}/location` whenever online or on a trip — replaces the previous fixed simulated coordinate entirely. Falls back to a fixed point if geolocation is denied/unavailable so the demo still works without permissions.
- **`RiderDashboard`** now polls `GET /trips/{id}/driver-location` every 3s while a trip is `accepted` or `in_progress`, feeding the live car marker on the map — this is the actual "see your driver moving" feature, built on real (or fallback) GPS data end to end.

## Bug fixed
The OTP was incorrectly still shown to the rider during `in_progress` (should only show during `accepted`, before the driver has confirmed pickup) — `trip.status === "accepted" || trip.status === "in_progress"` was narrowed to just `"accepted"`.

## Honest scope notes (consistent with existing project-wide simplifications)
- Distance/ETA still uses haversine (straight-line), not a real routing engine — a real "time to reach" would need a paid routing API (Google/Mapbox Directions). Distance shown is accurate as pickup/drop coordinates change; ETA is not modeled as a separate real-time-decreasing value yet (would need average speed assumptions layered on top of the shrinking haversine distance to the destination — a reasonable next increment if wanted, still without needing a paid routing API).
- Both driver and rider poll (3s intervals) for live location rather than a WebSocket push for position updates specifically — consistent with the existing pattern where WebSocket push is reserved for discrete notification EVENTS (trip.completed, driver.matched, payment.*), while continuously-changing values (like a moving position) are polled. This is a legitimate architectural choice, not an oversight — many real systems use exactly this split.

## Verified
- Fare estimate formula unit-tested (already covered in note 18).
- New driver-location endpoints verified via direct async Redis calls (bypassing a known TestClient + redis.asyncio event-loop testing artifact documented in note 09) — geoadd/geopos confirmed working correctly for both present and missing drivers.
- Gateway's new `/trips/{id}/driver-location` authorization tested: trip party sees 200, outsider sees 403, no-driver-yet trip sees 404.
- Full TypeScript compile + production build clean.

## Still to do
- Live test in an actual browser (pending — requires location permission prompts, which can't be simulated headlessly)
- Real routing-based ETA (ruled out for now — would need a paid API key)
- Offer timeout / auto-reject after N seconds if driver never responds
