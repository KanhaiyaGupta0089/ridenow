# 20 — Address search with autocomplete

## What was built
- **`api/geocoding.ts`**: wraps Nominatim (OpenStreetMap's free geocoder, no API key) — `searchAddress(query)` for forward geocoding (text -> list of {displayName, lat, lng} candidates) and `reverseGeocode(lat, lng)` for the opposite direction (coordinates -> a human-readable address string).
- **`AddressSearchInput`**: a reusable debounced (400ms) search box with a dropdown of live suggestions, click-outside-to-close. Debouncing is a real requirement here, not just a nicety — Nominatim's usage policy caps free usage at ~1 request/second, and firing a request on every keystroke would blow through that immediately.
- **`LocationPickerMap`** rewritten to wire search boxes to the map two-way: selecting a search suggestion moves the pickup/drop pin; clicking or dragging a pin on the map instead reverse-geocodes the new coordinates back into readable text in the corresponding search box. Either interaction method (search OR map) keeps both in sync.

## Known constraint (documented honestly)
Nominatim's usage policy asks for a custom `User-Agent` identifying the calling app — browsers block JavaScript from setting that header directly (a security restriction, not something we can work around client-side). Used `Accept-Language` instead, which browsers do allow, as the practical substitute. This is a real limitation of doing geocoding directly from the browser rather than proxying it through our own backend; acceptable for this project's demo/resume scope, would need a backend proxy (or a paid geocoding provider with a proper API key) for real production use.

## Verified
- TypeScript compile clean, production build clean.
- Manual reasoning check: search selection sets lat/lng directly (no round-trip needed); map interaction correctly awaits reverseGeocode before updating the text field, with a "Locating address…" placeholder shown during the request.

## Still to do
- Live test in browser (pending) — this is the first feature that makes real outbound calls to a third-party service (Nominatim) directly from the browser, worth confirming CORS/network behavior works as expected outside of local reasoning
