# 04 — rider-service

## What was built
Full rider-service, mirroring auth-service's structure/patterns:
- `Rider` model: id (UUID), user_id (UUID, unique+indexed, references auth-service's User.id by value only — see doubts.txt Q8), default_pickup_address, rating (default 5.0), created_at/updated_at via a TimeStampMixin.
- `POST /riders` — create profile, 409 `rider_exists` if user_id already has one.
- `GET /riders/{user_id}` — fetch profile, 404 `rider_not_found` if missing.
- Async SQLAlchemy throughout, shared logging + exception handling via libs/common, own Postgres db (rider_db, host port 5434, container port 8002).
- Added rider-db + rider-service to docker-compose.yml; api-gateway's depends_on updated to include rider-service (proxy routes not added yet).

## Key fix during scaffolding
User's first draft of models.py had TimeStampMixin incorrectly inheriting from Base (would create a phantom table), an integer PK (inconsistent with UUID used elsewhere), and duplicated name/email/phone fields that belong to auth-service — violates the identity-lives-in-auth-service decision from Q1. Corrected: plain mixin class, UUID PK, removed duplicated fields, added user_id as the actual link to auth-service.

## Verified (TestClient + mocked DB, no live Postgres)
Create -> 201, duplicate create -> 409, get existing -> 200, get missing -> 404. All working.

## Still to do
- api-gateway proxy routes for /riders/*
- driver-service (next)
- Live docker compose test against real Postgres
