# FieldTime System Overview

> **Diátaxis role: Explanation** — this page describes what the system is made of and why it is shaped this way. For provisioning steps see the [infrastructure guides](../infrastructure/provisioning-guide.md); for runtime message/data paths see [Data Flow](data-flow.md).

FieldTime is a field time-tracking platform for technicians. Field agents clock in/out from a web frontend; raw punch events are ingested asynchronously through Azure Service Bus, aggregated into timesheets in PostgreSQL, and managed by an HR back office that also integrates with two external SaaS systems (Lucca HR and PlanningPME). Everything runs in a single Azure resource group (`rg-fieldtime-prod`, region `francecentral`), provisioned by Terraform (`terraform/environments/prod/`).

> **Ownership note**: Entra ID tenant administration and permission management (role/group assignment, service principals, custom role definitions) are tenant-level concerns handled outside this repository and are out of scope here.

## Component inventory

| Component | Azure resource | Source | Purpose |
|---|---|---|---|
| Frontend | Static Web App `swa-fieldtime-prod` (Standard, `westeurope`) | `services/frontend/` (React + Vite + XState) | Field and HR UI; built-in Entra ID auth; proxies `/api/*` to its linked backend |
| Worker | Container App `ca-fieldtime-worker-prod` | `services/worker/` (Python 3, aiohttp, Poetry) | REST API (`:8080`), two Service Bus consumers, health endpoint (`:9000`); linked as the SWA backend and locked down to SWA-authenticated traffic |
| Auto-validate job | Container Apps Job `job-auto-validate` | `services/worker/src/cli/auto_validate.py` | Cron `0 2 * * *` — validates aged pending timesheets |
| Inactivity job | Container Apps Job `job-inactivity-check` | `services/worker/src/cli/inactivity_check.py` | Cron `0 6 * * 1` — detects inactive technicians, publishes a notification message |
| Database | PostgreSQL Flexible Server `psql-fieldtime-prod` (`B_Standard_B1ms`), database `fieldtime` | `database/migrations_*` (Flyway-style SQL) | System of record; PostGIS enabled; **Entra ID auth only** (`password_auth_enabled = false`) |
| Messaging | Service Bus namespace `sb-fieldtime-prod` | `terraform/environments/prod/queue.tf` | Queues `raw_time_entries_queue` (punch ingestion) and `notification_queue` (email notifications) |
| Email | Azure Communication Services (data location: Europe) | `terraform/modules/acs/` | Outbound email (inactivity reports) via `azure-communication-email` |
| Registry | ACR `acrfieldtimeprod` | `terraform/modules/acr/` | Images for the worker and jobs |
| Secrets | Key Vault `kv-fieldtime-prod` | `terraform/modules/keyvault/` | Third-party API keys and the SWA deployment token |
| Observability | Log Analytics workspace | `terraform/modules/log_analytics/` | Log sink for the Container Apps Environment |
| Compute platform | Container Apps Environment `cae-fieldtime-prod` | `terraform/modules/cae/` | Hosts the worker app and both jobs |

> A PostgREST-based API gateway container app existed historically; it was unused, exposed a vulnerability surface, and was removed along with its pipeline, Dockerfile, and the `PGRST-*` secrets.

## High-level architecture

```mermaid
graph LR
    subgraph Internet
        U[Technician / HR user]
        LUCCA[Lucca HR API]
        PME[PlanningPME API]
    end

    subgraph SWA["Static Web App (Entra ID auth)"]
        FE[React frontend]
    end

    subgraph CAE["Container Apps Environment"]
        W["Worker (aiohttp :8080, health :9000)<br/>Easy Auth: SWA-only"]
        J1[["job-auto-validate (daily 02:00)"]]
        J2[["job-inactivity-check (Mon 06:00)"]]
    end

    SB[("Service Bus<br/>raw_time_entries_queue<br/>notification_queue")]
    DB[("PostgreSQL<br/>schema: api — Entra auth only")]
    ACS[Azure Communication Services]
    KV[Key Vault]

    U --> FE
    FE -- "/api/* (linked backend)" --> W
    W <--> SB
    W --> DB
    W --> LUCCA
    W --> PME
    W --> ACS
    J1 --> DB
    J2 --> DB
    J2 -- publish --> SB
    KV -. secret refs .-> W
```

## Why this shape

**Asynchronous ingestion.** Field punches (`POST /api/v1/tech/field/time-entry` and `/time-adjustment`) are not written to the database in the request path. The worker's `TechService` publishes them to `raw_time_entries_queue`, and the worker's own `TimeEntryMessageConsumer` consumes, validates (Pydantic), and persists them (`api.raw_events` → timesheet generation). This decouples field-device latency from database writes and gives dead-lettering for malformed payloads. See [Data Flow](data-flow.md#flow-1--field-time-entry-ingestion).

**Single worker, multiple roles.** One container (`src/main.py`) runs the aiohttp API, both Service Bus consumers, and the health server as asyncio tasks sharing an `asyncpg` pool. Batch workloads that don't need to be resident (auto-validation, inactivity detection) are separate Container Apps Jobs reusing the same image with a different `command`.

**Secretless data plane.** The database accepts **only** Entra ID authentication — password auth is disabled at the server (`terraform/modules/postgresql/main.tf`) and no database password exists anywhere (state, Key Vault, or env). The worker and jobs obtain tokens at connect time (`src/infrastructure/db/entra_auth.py` via `DefaultAzureCredential`); Service Bus and ACS likewise use managed identities (Service Bus has `local_auth_enabled = false`). Key Vault holds only third-party credentials (Lucca/PME) and the SWA deployment token.

**Least-privilege identities.** Two user-assigned managed identities (defined in `terraform/environments/prod/security.tf`):

| Identity | Used by | Role assignments |
|---|---|---|
| `id-fieldtime-prod` | Worker, auto-validate job | `AcrPull` (ACR), `Key Vault Secrets User` (KV), `Azure Service Bus Data Sender` + `Data Receiver` (namespace scope), custom ACS email sender role (`00000000-0000-0000-0000-000000000000`, ACS scope) |
| `fieldtime-inactivity-job` | Inactivity job only | `AcrPull` (ACR), `Azure Service Bus Data Sender` scoped to `notification_queue` **only** |

The inactivity job's identity deliberately cannot receive messages or read Key Vault; it can only pull its image, read the database (via a dedicated PostgreSQL role, `database/migrations_system/V1.2__Create_Inactivity_Job_Role.sql`), and enqueue a notification.

**Authorization at the edge, enforced twice.** `services/frontend/staticwebapp.config.json` gates routes before requests reach the worker: `/api/v1/tech/*` and `/api/v1/hr/planning` require any `authenticated` user; every other `/api/*` route requires the custom `fieldtime_rh` role. Login is Entra ID (`/.auth/login/aad`). Two additional layers prevent bypassing the SWA:

1. **Platform lockdown** — an Easy Auth `authConfigs` resource on the worker (`backend_auth_lockdown` in `terraform/modules/swa/main.tf`) returns 401 to any client not authenticated as the Static Web App, so the worker's public FQDN is unusable directly.
2. **In-app middleware** — `src/infrastructure/auth/swa_auth.py` (enabled by `SWA_AUTH_ENABLED`, default on) re-validates the `X-MS-CLIENT-PRINCIPAL` header against a mirror of the SWA route/role rules, returning 401/403 independently of the platform.

## External integrations

| System | Client | Auth | Used for |
|---|---|---|---|
| Lucca HR (`https://acme.ilucca.net/api/v3`) | `src/infrastructure/clients/lucca_client.py` | API key (`LUCCA-API-KEY` from Key Vault) | HR data (leaves/absences) consumed by `HRService` |
| PlanningPME (`https://api.planningpme.com/acme`) | `src/infrastructure/clients/pme_client.py` | API key + service token (`PME-API-KEY`, `PME-API-TOKEN`) | Planning data consumed by `HRService` |
| Azure Communication Services | `src/infrastructure/clients/acs_email_client.py` | Managed identity | Sends inactivity report emails from `DoNotReply@<acs-domain>` to `MANAGER_EMAIL` |

## CI/CD (overview)

Four Azure DevOps pipelines under `pipelines/`, one per deployable unit: `azure-pipelines-tf.yml` (Terraform validate/plan → gated apply), `azure-pipelines-worker.yml` (Python CI → Docker build/scan → Container App update), `azure-pipelines-db.yml` (SQL migrations), `azure-pipelines-frontend.yml` (Node build/scan → SWA deploy using the `SWA-DEPLOYMENT-TOKEN` Key Vault secret). Detailed in the infrastructure and worker guides.

## Known observations / points to confirm

1. **Out-of-band secrets.** `LUCCA-API-KEY`, `PME-API-KEY`, and `PME-API-TOKEN` are *referenced* by the worker but never created by Terraform — they must be seeded into Key Vault manually before first deployment. Only `SWA-DEPLOYMENT-TOKEN` is Terraform-managed.
2. **PostgreSQL firewall is open to all Azure services** (`0.0.0.0` rule in `terraform/modules/postgresql/main.tf`), not restricted to the Container Apps Environment.

*(Resolved since first draft: the unused PostgREST gateway and its misconfigured `PGRST-DB-URI` were removed; the worker's direct-FQDN auth bypass is closed by the Easy Auth lockdown + middleware; the database no longer has a password at all; the worker CD now updates the Container Apps Jobs' images alongside the app — see [Docker Build § The pipeline](../worker-service/docker-build.md#the-pipeline-pipelinesazure-pipelines-workeryml).)*

## Related pages

- [Data Flow](data-flow.md) — runtime paths through the system (Explanation)
- [Infrastructure](../infrastructure/terraform-layout.md) — Terraform layout, modules, provisioning, identity/RBAC
- [Worker Service](../worker-service/architecture.md) — internals, local setup, Docker, configuration
- [Messaging & APIs](../messaging-and-apis/servicebus-consumers.md) — queue contracts, HTTP API, external clients
