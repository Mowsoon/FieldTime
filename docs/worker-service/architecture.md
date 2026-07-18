# Worker Service Internal Architecture

> **Diátaxis role: Explanation** — how `services/worker/` is layered and why. Where the worker sits in the system: [System Overview](../architecture/system-overview.md). Endpoint/consumer contracts: [HTTP API](../messaging-and-apis/http-api-reference.md) and [Service Bus Messaging](../messaging-and-apis/servicebus-consumers.md) references.

## Layering

The worker follows a ports-and-adapters (hexagonal) layout. Dependencies point inward only: `infrastructure` → `application` → `domain`; `domain` imports nothing outside itself.

```
src/
├── main.py                  # composition root (long-running service)
├── config.py                # env-var configuration (see configuration-reference.md)
├── cli/                     # alternative entrypoints for Container Apps Jobs
│   ├── auto_validate.py     #   daily timesheet auto-validation (SQL only)
│   └── inactivity_check.py  #   weekly inactivity detection → notification queue
├── domain/                  # pure business logic — no I/O, no Azure, no aiohttp
│   ├── models.py            #   Pydantic models & enums (single file, ~17 types)
│   ├── exceptions.py
│   ├── parsers/             #   lucca_parser, pme_parser, payload_parser
│   ├── rules/               #   time_rules (business time constraints)
│   └── services/            #   timesheet_generator/aggregator/mutation,
│                            #   planning_aggregator, excel_exporter
├── application/
│   ├── interfaces.py        #   ports: HRRepository, TechRepository,
│   │                        #          SharedRepository, EmailSender (ABCs)
│   └── services/            #   use-cases: hr_service, tech_service, timesheet_service
└── infrastructure/          # adapters
    ├── db/                  #   entra_auth, asyncpg repositories, mappers, queries
    ├── clients/             #   lucca_client, pme_client, acs_email_client
    ├── handlers/            #   aiohttp route handlers (hr, tech, shared)
    ├── messaging/           #   servicebus_consumer, notification_consumer
    ├── auth/                #   swa_auth middleware (SWA principal validation)
    ├── monitoring/          #   health_server
    └── docs/                #   swagger_utils + per-route OpenAPI YAML
```

Key structural decisions:

- **Ports as ABCs** (`application/interfaces.py`): application services depend on `HRRepository`/`TechRepository`/`SharedRepository`/`EmailSender` abstractions; the asyncpg repositories and the ACS client implement them. This is what allows the 100%-coverage unit test suite to run with in-memory fakes and no Azure/DB access.
- **Domain is deterministic**: parsers turn external payloads (Lucca leaves, PME events, queue messages) into models; services compute timesheet aggregation/mutations and the Excel export; nothing in `domain/` performs I/O.
- **Application services are thin orchestrators**: e.g. `HRService.get_planning` fans out to Lucca + PME concurrently (`asyncio.gather`), merges via `PlanningAggregator`, joins with DB timesheets. `TechService` is write-side: it validates day-lock rules then *publishes* to Service Bus rather than writing to the DB ([Data Flow § Flow 1](../architecture/data-flow.md#flow-1--field-time-entry-ingestion)).
- **One Pydantic model set** serves as both API DTOs and queue message contracts (`TimeEntryCreate`, `ManualTimeAdjustmentMessage`, `InactivityReportMessage`, …) — producer and consumer live in the same codebase, so the schema is enforced at both ends by the same classes.

## The composition root (`src/main.py`)

Startup sequence, in order:

1. `DefaultAzureCredential` + `EntraTokenProvider` — one credential shared by DB, Service Bus, and ACS.
2. `asyncpg` pool (min 2 / max 10). The token provider's `get_token` coroutine is passed **as the password callable**, so every new pool connection fetches a fresh Entra token (scope `https://ossrdbms-aad.database.windows.net/.default`) — no token-expiry handling needed anywhere else.
3. `HealthServer` on `HEALTH_PORT` (9000) — a *separate* aiohttp app serving only `GET /health` from the in-memory `AppHealth` state. This is the liveness probe target in Terraform.
4. Service Bus client + a queue **sender** for `raw_time_entries_queue` (given to `TechService`).
5. Repositories → services → handlers; handlers register routes on the API app. The app is created with `swa_auth_middleware` unless `SWA_AUTH_ENABLED` is false.
6. `SwaggerDocs` mounts interactive OpenAPI UI at `/api/v1/docs` (specs live in `infrastructure/docs/yaml/`).
7. Both consumers (`TimeEntryMessageConsumer`, `NotificationMessageConsumer`) are started as asyncio tasks from the API app's `on_startup` hook; each opens its own `DefaultAzureCredential` internally. If the Service Bus namespace/queue env vars are empty, a consumer logs a warning and stays disabled instead of crashing — this is what makes a partial local run possible.
8. API server binds `API_HOST:API_PORT` (default all interfaces:8080), then the main coroutine parks in an infinite sleep; cleanup hooks close consumers, sender, client, email client, runner, pool, credential in order.

So a single container runs **two aiohttp servers** (API :8080, health :9000) **and two queue consumers** over one shared DB pool and identity.

## CLI entrypoints (`src/cli/`)

Both are self-contained scripts (own credential, own small pool of 1–2 connections) run as Container Apps Jobs with `python -m`:

| Entrypoint | What it does | Writes |
|---|---|---|
| `src.cli.auto_validate` | One `UPDATE api.timesheets` statement: `PENDING`/`MODIFIED` → `VALIDATED` for `(tech, day)` groups whose `TRAJET_ALLER` is older than 7 days | DB only |
| `src.cli.inactivity_check` | `SELECT` technicians with no `raw_events` in 7 days; publish an `InactivityReportMessage` to `notification_queue` (skips publishing when the list is empty) | Service Bus only |

Neither imports the API/handler stack — they reuse only `Config`, `EntraTokenProvider`, and (for inactivity) the Service Bus SDK. Their schedules and identities are defined in Terraform ([`locals.aca_jobs`](../infrastructure/terraform-layout.md#prod-root-key-mechanics), [Identity & RBAC](../infrastructure/identity-and-rbac.md)).

## Request authentication (`infrastructure/auth/swa_auth.py`)

The middleware mirrors `staticwebapp.config.json` route rules (most-specific first): `/api/v1/tech/*` and `/api/v1/hr/planning` need role `authenticated`; any other `/api/*` needs `fieldtime_rh`; non-`/api` paths (health, docs) pass through. Roles come from the base64-JSON `X-MS-CLIENT-PRINCIPAL` header injected by the SWA proxy; absent/malformed → 401, missing role → 403. This is the in-process half of the two-layer lockdown described in [Identity & RBAC § Trust boundaries](../infrastructure/identity-and-rbac.md#trust-boundaries-worth-knowing).

## Error-handling conventions

- Consumers: deterministic parse/validation errors → **dead-letter**; unexpected runtime errors → **abandon** (redelivery). Exact exception lists: [Service Bus Messaging § settlement](../messaging-and-apis/servicebus-consumers.md#consumer-runtime-behavior-both-consumers).
- `TechService` raises `PermissionError("Journée verrouillée par la validation RH")` when a technician's day is HR-locked — surfaced as a **403** by the handler. If the lock lands *after* enqueue, the repository raises `ValidatedEventMutationError` instead; the time-entry consumer completes the message and queues a rejection email to the technician (see [Service Bus Messaging § lock race](../messaging-and-apis/servicebus-consumers.md#producer-side-guard-and-lock-race)).
- Domain-specific exceptions live in `domain/exceptions.py`.

## Testing strategy

`tests/` mirrors `src/` one-to-one. Enforced by `pyproject.toml`:

- `pytest-asyncio` in `auto` mode (async tests need no decorator).
- Coverage: **branch coverage, `fail_under = 100`** over `src/`, with only `main.py` and `config.py` omitted. Any uncovered branch fails CI — new code must ship with exhaustive tests or explicit `pragma: no cover`.
- Style/SAST gates in the same pipeline stage: Black (line length 100), Flake8 (max complexity 10), Bandit (B101–B107), pip-audit on exported main dependencies.

See [Local Setup Tutorial](local-setup-tutorial.md) to run the identical gates locally, and [Docker Build](docker-build.md) for the image and CD pipeline.
