# RideNow — Learning Notes

Brief notes on concepts/technologies encountered while building this project. Meant as a quick study reference to revisit later — see `doubts.txt` for the full Q&A version of anything discussed in depth.

---

## Entity vs State/Status
An **entity** is a persistent thing with its own identity (e.g. a Rider, a Driver). **State/status** is a value that changes over that entity's lifetime (e.g. `available`, `on_trip`, `offline`). Don't model different states as different entities.

## Rider vs Driver
- **Rider** = the customer/passenger who requests and pays for rides.
- **Driver** = the vehicle operator who provides rides.
Two separate roles/entities, each with their own status field — not two states of one entity.

## Database-per-service pattern
Each microservice owns its own database; no service reads/writes another service's tables directly. Keeps services independently deployable and prevents tight coupling through shared schema.

## Bounded Context (Domain-Driven Design)
A way of deciding service boundaries by business concept/meaning, not by how similar two tables look. E.g. "rider" and "driver" both look like "a user" but belong to different bounded contexts because they behave differently in the business.

## Data duplication vs single source of truth
In distributed systems some field duplication across services (e.g. a cached name) is a normal, accepted tradeoff — not automatically a bug. The key is having one service own the authoritative copy (source of truth), e.g. auth-service owns identity; other services reference it by ID.

## Repository pattern
A thin layer (`repository/`) that only talks to the database, separate from route/business logic (`api/`). Lets you test business logic without a real DB and keeps route handlers readable as logic grows.

## 12-factor app config
Configuration (DB URLs, secrets, ports) comes from environment variables, never hardcoded in source. Same code runs in dev/staging/prod by changing env vars only. `.env` files hold real values locally and are gitignored; `.env.example` documents which variables exist with placeholder values.

## Symmetric vs asymmetric JWT signing (HS256 vs RS256)
HS256 = one shared secret both signs and verifies the token (used here between auth-service and api-gateway — simpler, but the secret must be held by every service that verifies tokens). RS256 = a private key signs, a public key verifies — only the issuing service (auth-service) needs the private key; other services can verify with just the public key, so a leak in a verifying service doesn't expose signing ability. Stricter production setups prefer RS256.

## API Gateway pattern
A single entry point that all client requests go through, which handles cross-cutting concerns (auth verification, routing/proxying to backend services, rate limiting) so individual services don't each reimplement them.

## Virtual environments: one per service, not global
Each service gets its own `.venv` built from its own `requirements.txt`, mirroring the isolation Docker already gives each service's container in production. A single shared venv across all services would let a dependency upgrade in one service silently break another — breaking the "independent deployability" promise microservices are built around.

## Async vs sync in FastAPI — the actual rule
FastAPI runs plain `def` routes in a thread pool automatically, so a blocking (sync) call inside one is safe — it just occupies a worker thread. The real danger is a blocking/sync call inside an `async def` route: that blocks the single event loop and stalls EVERY other concurrent request the process is handling, not just the current one. Async is only a net win if the whole chain (DB driver, session, queries) is actually async end-to-end (e.g. asyncpg + AsyncSession + `await db.execute(...)`) — mixing sync DB calls into async routes is worse than staying fully sync.

## SQLAlchemy 2.0 select() vs legacy .query()
The old `.query(Model).filter(...)` API is sync-only and doesn't support SQLAlchemy's async engine at all. The modern replacement — `select(Model).where(...)` executed via `await db.execute(...)`, then `.scalar_one_or_none()` / `.scalars().all()` to extract results — works for both sync and async sessions. New code should default to `select()`.

## Class vs function — when each belongs
Use a class when there's persistent state plus behavior tied to that state (a DB model, a Pydantic schema, an object tracking a multi-step process). Use a plain function when logic is stateless — input in, output out (a password hasher, a JWT encoder, a logging setup call). Wrapping stateless logic in a class "for structure" is a known anti-pattern (sometimes called "class as namespace") — FastAPI's own idiomatic style favors functions plus dependency injection (`Depends(...)`) over classes for this kind of code.

## Structured (JSON) logging
Log each line as a JSON object with fixed fields (timestamp, level, service, message, plus custom fields like user_id or incident_id) instead of a free-text sentence. Log aggregation tools (Datadog/ELK/CloudWatch) can filter and correlate on exact fields without fragile text-parsing — essential once logs from many services are interleaved together.

## Global exception handler pattern (expected vs unexpected errors)
Split errors into two families: expected/business errors (a custom exception hierarchy like `NotFoundError`, `ConflictError` — deliberately raised, logged at WARNING, mapped to their own HTTP status code) vs unexpected bugs (any other uncaught exception — logged at ERROR with a full traceback and a generated `incident_id`, returned to the client as a generic message with no internal details leaked). Only the second category should ever trigger alerting — expected errors like a normal 404 are not incidents.

## Stub-now-swap-later seam
Build the interface/call site for a feature you don't want to fully implement yet (e.g. `track_error()` for alerting) as a function with the right signature and a placeholder body (a print statement). Every caller stays correct; swapping the stub for a real integration (Sentry SDK, email/SMS) later only touches that one function's internals.

## Why not email on every error
Email has no deduplication or throttling — a bad deploy causing rapid repeated errors floods the inbox (and can get a sending domain blacklisted). Production systems either use purpose-built error trackers (Sentry, Rollbar — auto-dedupe, can alert with throttling) or set alert rules on error RATE from structured logs (e.g. "more than N errors/min"), not one alert per error.

## Mixins in SQLAlchemy (and Python generally)
A mixin is a plain class (NOT inheriting from your ORM's Base) that only holds reusable fields/behavior, meant to be combined with a real model via multiple inheritance (e.g. `class Rider(Base, TimeStampMixin)`). If a mixin accidentally inherits from `Base` too, the ORM tries to map it to its own table — a common bug. Mixins are how `created_at`/`updated_at` get reused across every model without copy-pasting the columns.

## Cross-service "foreign keys" are application-enforced, not database-enforced
A real `ForeignKey` constraint only works within a single database — Postgres can't validate a reference into a totally separate database. In microservices with database-per-service, a column like `Rider.user_id` still holds the same ID value as the other service's row, but nothing at the database level stops it from pointing at a user_id that doesn't exist. That guarantee has to come from the application (e.g. only ever writing a user_id that came from a verified JWT). This is a real tradeoff of splitting databases, not a mistake to "fix."

## Trip lifecycle (saga) — the 4 real states
A trip moves through 4 stages, not fewer:
1. **requested** — rider books, no driver assigned yet.
2. **accepted** — a driver said yes (matching found them, driver tapped accept). Rider can see the car coming, but the ride hasn't actually started.
3. **in_progress** — driver reaches the rider and types the OTP the rider shows them. Only once the OTP matches does the trip actually "start." This step exists to confirm the driver picked up the right person (a real safety/fraud check ride-hailing apps use).
4. **completed** — driver drops rider off, trip ends.

## Orchestrator, in plain terms
Think of planning a birthday party. You're in charge (the orchestrator = trip-service). You don't bake the cake or set up decorations yourself — you tell the cake person and decoration person what to do, and they report back to YOU, never to each other directly.
Same idea: trip-service tells matching-service "find a driver" and payment-service "charge this rider" — those services report results back to trip-service, they never talk to each other. This keeps the system simple to trace: there's always one place (trip-service) that knows a trip's current status, instead of services messaging each other in a tangled web that's hard to debug.

## WebSocket, in plain terms
Normal HTTP: client asks once, server answers once, connection closes. WebSocket: client and server open ONE connection and keep it open — either side can send a message at any time. This is what lets a server *push* "your trip was matched" the instant it happens, instead of the client repeatedly polling "any updates yet?".

## WebSocket auth differs from normal HTTP auth
Browsers can't set custom headers (like `Authorization: Bearer ...`) when opening a WebSocket connection — only the URL is controllable. The common workaround: pass the token as a query parameter instead (`ws://host/ws?token=<jwt>`).

## In-memory connection registry — and its real limitation
A simple `{user_id: websocket}` dictionary in the server process is enough to track "who's connected" for ONE instance of a service. It breaks down if you ever run multiple instances of that service (e.g. behind a load balancer) — instance A has no idea who's connected to instance B. Production systems solve this with a shared layer like Redis pub/sub. Fine to skip for a single-instance project, but worth knowing it's a real scaling limit, not an oversight.

## Always persist, then attempt live delivery
When a service can both push live (WebSocket) and store durably (DB), the safe order is: persist first, unconditionally, then TRY to push live and just note whether it landed. If you pushed live first and persistence failed, a delivered-but-unrecorded notification could be lost forever with no trace. If you persist first, even a live-push failure (or nobody being connected) still leaves a durable record the client can fetch later.

---

*(More entries will be appended here as new concepts come up during the build.)*
