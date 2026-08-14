# 05 — api-gateway proxy routes for rider-service

## What was built
- `POST /riders` and `GET /riders/{user_id}` added to api-gateway, both gated with `require_role("rider")`.
- `proxy()` extended with a `json_override` param so a route can rewrite the outgoing body instead of blindly forwarding the client's raw body.
- `POST /riders` reads the authenticated user's `user_id` from their own JWT and overwrites whatever `user_id` was in the request body before forwarding to rider-service — closes an authorization gap where a rider could otherwise pass an arbitrary user_id and create/query another user's profile.

## Verified (TestClient, mocked httpx upstream call)
- Rider submitting a body with a different (attacker) user_id -> upstream receives the correct user_id from their own JWT instead.
- Driver calling a rider-only route -> 403 `insufficient_role`.
- GET passthrough works normally (no body to tamper with).

## Still to do
- driver-service
- Same "inject user_id from JWT" pattern will need to apply to driver-service's create-profile route too
