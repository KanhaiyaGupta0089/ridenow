# 01 — auth-service + api-gateway

## What was built
- **auth-service** (FastAPI + Postgres): signup, login, refresh, verify endpoints.
  - `User` model: id (UUID), email, phone, hashed_password, role (rider/driver only via signup), is_active, created_at.
  - Layered structure: `api/` (routes) -> `repository/` (DB queries) -> `domain/` (models) -> `schemas/` (request/response validation) -> `core/` (config, db session, security helpers).
  - Passwords hashed with bcrypt via passlib. JWTs signed with HS256 via python-jose.
  - Access token (30 min) + refresh token (7 days), both carry `sub` (user_id) and `role` claims.
- **api-gateway** (FastAPI): single entry point on port 8000.
  - Proxies `/auth/*` to auth-service unauthenticated (signup/login can't require a token).
  - `get_current_user` dependency decodes the JWT locally (no network call to auth-service per request) and exposes `require_role(*roles)` for role-gated routes.
  - `/me` is a demo authenticated route returning the decoded user_id + role.
- **docker-compose.yml** at root: auth-db (Postgres 16), auth-service (port 8001 host-side), api-gateway (port 8000 host-side, the one clients actually call).
- `.env.example` in each service + real `.env` (gitignored) with a shared generated `JWT_SECRET_KEY` — must match between auth-service and api-gateway since the gateway verifies tokens signed by auth-service.

## Key decisions
- Gateway verifies JWTs **locally** by decoding with the shared secret, instead of calling auth-service's `/verify` endpoint on every request — cheaper, fewer network hops. `/verify` still exists in auth-service for any service that can't/shouldn't hold the JWT secret directly.
- `role` embedded directly in the JWT payload so downstream authorization checks don't need a DB lookup.
- Signup endpoint only allows `role: rider | driver` — admin accounts are never self-service created.
- DB tables currently created via `Base.metadata.create_all()` on startup (fast for early dev). **TODO before "production-grade" label:** replace with Alembic migrations.

## How to run
```
cd microserviec
sudo usermod -aG docker $USER   # one-time, then `newgrp docker` or re-login
docker compose up -d --build
```
Gateway is at http://localhost:8000, auth-service directly at http://localhost:8001 (mostly for debugging).

## Still to do
- Alembic migrations for auth-service
- rider-service, driver-service (next step)
- Automated tests (pytest) for signup/login/token flows
- CI pipeline
