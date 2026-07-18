# FieldTime

A production field time-tracking platform for technicians, built end-to-end on Azure: field agents clock in/out from a PWA frontend, punch events are ingested asynchronously through Azure Service Bus, aggregated into timesheets in PostgreSQL, and managed by an HR back office integrated with two external SaaS systems (Lucca HR and PlanningPME).

> **Portfolio notice** — this repository is an **anonymized snapshot** of a production system I designed and built solo. Company name, cloud resource identifiers, tenant URLs, emails, and GUIDs have been replaced with fictitious values (`example.com`, `acme`, zeroed GUIDs, the `fieldtime` project name). It is published to showcase architecture and code quality, **not to be deployed as-is** — real secrets, tenant configuration, and role definitions live outside this repo by design.

## What it does

- **Asynchronous punch ingestion** — field clock-in/out events go through a Service Bus queue rather than the request path, decoupling field-device latency from database writes and giving dead-lettering for malformed payloads.
- **Timesheet lifecycle** — raw events are aggregated into daily timesheets with domain rules (locking, HR validation, auto-validation of aged entries via a scheduled job), plus Excel export.
- **HR back office** — technician CRUD, planning view (merged from PlanningPME + Lucca leave data), timesheet review/validation.
- **Notifications** — a weekly job detects inactive technicians and emails a report through Azure Communication Services; HR-lock rejections notify the technician.

## Architecture highlights

- **Hexagonal worker service** (Python 3 / aiohttp / asyncpg): one container runs the REST API, two Service Bus consumers, and a health server as asyncio tasks; batch workloads (auto-validate, inactivity check) reuse the same image as Container Apps Jobs with different commands.
- **Fully secretless data plane**: PostgreSQL accepts Entra ID tokens only (`password_auth_enabled = false` — no DB password exists anywhere), Service Bus has local auth disabled, ACR admin disabled; managed identities everywhere. Key Vault holds only third-party API keys.
- **Least-privilege identities**: the inactivity job's identity can pull its image, read the DB through a dedicated PostgreSQL role, and send to exactly one queue — nothing else.
- **Defense in depth at the edge**: Static Web App route rules → Easy Auth lockdown on the worker (401 to any non-SWA client) → in-process middleware re-validating the `X-MS-CLIENT-PRINCIPAL` header.
- **Everything as code**: 13 local Terraform modules, four Azure DevOps pipelines (Terraform plan/gated-apply with TFLint + Checkov, worker CI/CD with Trivy scan, Flyway-style SQL migrations, frontend build/deploy), row-level security and grants in versioned SQL migrations.

```mermaid
graph LR
    U[Technician / HR user] --> FE[Static Web App - React/Vite/XState]
    FE -- "/api/*" --> W["Worker - aiohttp<br/>API + 2 Service Bus consumers"]
    W <--> SB[("Service Bus<br/>raw_time_entries_queue<br/>notification_queue")]
    W --> DB[("PostgreSQL<br/>Entra auth only")]
    W --> LUCCA[Lucca HR API]
    W --> PME[PlanningPME API]
    W --> ACS[Azure Communication Services]
    J1[["job-auto-validate (cron)"]] --> DB
    J2[["job-inactivity-check (cron)"]] --> DB
    J2 -- publish --> SB
```

## Stack

| Layer | Tech |
|---|---|
| Frontend | React 18, TypeScript, Vite, XState, TanStack Query, Dexie (offline PWA) |
| Backend | Python 3, aiohttp, asyncpg, Pydantic, Poetry |
| Database | PostgreSQL Flexible Server (PostGIS, RLS), Flyway-style SQL migrations |
| Infra | Terraform (13 local modules), Azure Container Apps, Service Bus, Key Vault, ACR, Static Web Apps, ACS |
| CI/CD | Azure DevOps pipelines — TFLint, Checkov, Trivy, Bandit, mypy, pytest |

## Repository layout

```
database/    Flyway-style SQL migrations (schema, functions, triggers, RLS, grants)
docs/        Diátaxis-organized documentation (architecture, infra, worker, APIs)
pipelines/   Azure DevOps pipelines (terraform / worker / db / frontend)
services/    frontend/ (React SPA) and worker/ (Python service + tests)
terraform/   bootstrap root, prod environment root, 13 reusable modules
```

## Documentation

Full documentation lives in [`docs/`](docs/README.md), organized by the [Diátaxis](https://diataxis.fr/) framework — start with the [System Overview](docs/architecture/system-overview.md) and [Data Flow](docs/architecture/data-flow.md).

## Author

Alban Munari — sole designer and developer (architecture, infrastructure, backend, frontend, CI/CD, documentation).
