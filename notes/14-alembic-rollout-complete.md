# 14 — Alembic rolled out to all remaining services

## What was done
Applied the same Alembic setup (proven in note 13 for trip-service and matching-service) to the three remaining services: auth-service, rider-service, driver-service.

For each: `alembic init alembic`, rewrote `env.py` to pull the DB URL from the service's own Settings and point `target_metadata` at `Base.metadata` with async engine bridging, generated a baseline migration, removed `Base.metadata.create_all()` from `main.py`, and updated the Dockerfile to `COPY` the alembic folder + run `alembic upgrade head && uvicorn ...` on container start.

All three baseline migrations came back as clean no-ops (`pass`/`pass`) — confirming these three services' live schemas already matched their SQLAlchemy models exactly (unlike trip-service/matching-service, which had real drift from mid-session model changes). The baseline migration still matters even when empty: it gives Alembic a starting revision to track future changes against.

## Current state
Every service in the project now manages its schema via Alembic migrations, run automatically on container startup. `Base.metadata.create_all()` — the original quick-start shortcut flagged as technical debt all the way back in note 01 — has been fully retired project-wide.

## Still to do
- notification-service, payment-service
- api-gateway proxy routes for /trips/*
- Offer timeout / auto-reject after N seconds if a driver never responds to an offer
