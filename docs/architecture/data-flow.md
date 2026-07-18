# FieldTime Data Flow

> **Diátaxis role: Explanation** — this page traces how data moves through the system at runtime and why each path is asynchronous or synchronous. Component inventory and rationale: [System Overview](system-overview.md). Message payload schemas and consumer error semantics: [Service Bus Messaging Reference](../messaging-and-apis/servicebus-consumers.md).

All paths below are derived from `services/worker/src/` and `terraform/environments/prod/`. Times are the cron expressions as written (Container Apps Jobs cron is UTC by default).

## Flow 1 — Field time entry ingestion

The write path for technician punches is asynchronous: the HTTP request only enqueues; persistence happens in a consumer inside the same worker process.

```mermaid
sequenceDiagram
    participant FE as Frontend (SWA)
    participant W as Worker aiohttp API
    participant Q as raw_time_entries_queue
    participant C as TimeEntryMessageConsumer
    participant DB as PostgreSQL (api schema)

    FE->>W: POST /api/v1/tech/field/time-entry (or /time-adjustment)
    W->>Q: TechService publishes JSON message
    W-->>FE: 202-style ack (request path ends here)
    Q->>C: message delivered
    C->>C: parse + Pydantic validation<br/>(TimeEntryCreate | ManualTimeAdjustmentMessage)
    alt valid
        C->>DB: log_time_entry / log_time_adjustment (raw_events, timesheets)
        C->>Q: complete_message
    else day locked since enqueue (ValidatedEventMutationError)
        C->>Q: rejection notice to notification_queue, then complete_message
    else validation / business error
        C->>Q: dead_letter_message (reason: ProcessingError)
    else transient runtime error
        C->>Q: abandon_message (redelivery)
    end
```

Key details:

- **Message routing heuristic** (`servicebus_consumer.py`): a payload containing `interventions` **and** (`is_incremental` or `home_departure_hour`) is treated as a `ManualTimeAdjustmentMessage`; anything else must validate as `TimeEntryCreate`. Both queues' producers and consumers live in the same codebase, so the contract is the Pydantic models in `src/domain/models.py`.
- **Error split**: `ValidatedEventMutationError` (day locked between enqueue and consumption) → complete + `AdjustmentRejectedMessage` published to `notification_queue` (the technician is emailed); deterministic failures (JSON decode, `ValidationError`, `TypeError`, `ValueError`, `KeyError`, `PermissionError`) → dead-letter; anything else → abandon, so Service Bus redelivers.
- Raw events land in `api.raw_events` (JSONB payload + PostGIS `GEOGRAPHY(Point)` location); timesheet rows in `api.timesheets` reference their originating raw event.

## Flow 2 — HR back-office operations (synchronous)

HR routes (`/api/v1/hr/*`) are classic request/response — no queue involved:

- **Technician CRUD** → `HRService` → `PostgresHRRepository` → `api.technicians`.
- **Planning** (`GET /api/v1/hr/planning`) → `HRService` fans out to the **Lucca** and **PlanningPME** HTTP clients and merges results with database state (`planning_aggregator.py`).
- **Timesheet read/edit/validate/export** → `timesheet_aggregator.py` / `timesheet_mutation_service.py`; export produces an Excel workbook (`excel_exporter.py`) returned over HTTP.

SWA route rules gate these: `hr/planning` needs `authenticated`; all other `/api/*` (hence `hr/*`) need the `fieldtime_rh` role. The worker enforces the same rules a second time in `swa_auth_middleware` (see [Cross-cutting](#cross-cutting-authentication-of-each-hop)).

## Flow 3 — Inactivity detection and email notification

Split across two components with distinct identities, connected by `notification_queue`:

```mermaid
sequenceDiagram
    participant J as job-inactivity-check (Mon 06:00)
    participant DB as PostgreSQL
    participant NQ as notification_queue
    participant NC as NotificationMessageConsumer (in worker)
    participant ACS as Azure Communication Services
    participant M as MANAGER_EMAIL

    J->>DB: SELECT technicians with no raw_events in 7 days (is_active only)
    J->>NQ: publish InactivityReport JSON<br/>{recipient, subject, inactive_technicians[], generated_at}
    NQ->>NC: message delivered
    NC->>NC: validate as InactivityReportMessage
    NC->>ACS: send email (plain text + HTML, French body)
    ACS->>M: "Weekly Inactivity Report"
    NC->>NQ: complete_message
```

- The job runs under the dedicated `fieldtime-inactivity-job` identity, whose Service Bus permission is **send-only on this one queue** — it cannot read messages or touch the main queue.
- If no technician is inactive, the job publishes nothing (`NotificationPublisher.publish` skips empty lists).
- The consumer dead-letters malformed reports and abandons on transient errors, same pattern as Flow 1.

## Flow 4 — Timesheet auto-validation (batch, DB-only)

`job-auto-validate` (daily 02:00, `src/cli/auto_validate.py`) runs a single UPDATE: timesheets in `PENDING`/`MODIFIED` status are set to `VALIDATED` for any `(tech_id, day)` whose `TRAJET_ALLER` entry is older than 7 days. No messaging, no HTTP — direct Entra-authenticated database access using the main app identity.

## Cross-cutting: authentication of each hop

| Hop | Mechanism |
|---|---|
| User → SWA | Entra ID (`/.auth/login/aad`), SWA role rules (`staticwebapp.config.json`) |
| SWA → worker | SWA linked-backend proxy + Easy Auth lockdown on the worker (`authConfigs` returns 401 to non-SWA clients); the worker additionally re-validates `X-MS-CLIENT-PRINCIPAL` roles in `swa_auth_middleware` (`src/infrastructure/auth/swa_auth.py`) |
| Worker/jobs → PostgreSQL | Entra ID token as password (`EntraTokenProvider` + `DefaultAzureCredential`); server accepts **only** Entra auth (`password_auth_enabled = false`); DB roles from `database/migrations_system/` |
| Worker/jobs → Service Bus | Managed identity + Azure RBAC (Data Sender / Data Receiver) |
| Worker → ACS email | Managed identity + custom email-sender role |
| Worker → Lucca / PME | Static API keys from Key Vault, injected as Container App secrets |

Entra ID tenant configuration and permission assignment behind these hops are managed outside this repository ([System Overview § Ownership note](system-overview.md)).
