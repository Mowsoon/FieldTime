# Worker Configuration Reference

> **Diátaxis role: Reference** — every environment variable read by the worker (`services/worker/src/config.py`), its default, who sets it in production, and which component consumes it. Production values are wired in `terraform/environments/prod/apps.tf` (worker) and `jobs.tf` (jobs).

Configuration is a single static `Config` class reading `os.getenv` at import time — no `.env` loader, no validation layer. Empty-string defaults mean "feature off or must be provided".

## Database

| Variable | Default | Prod source | Used by |
|---|---|---|---|
| `DB_HOST` | `localhost` | Terraform: `module.postgresql.server_fqdn` | `main.py`, both CLIs |
| `DB_PORT` | `5432` | Terraform: literal `"5432"` | same |
| `DB_USER` | `postgres` | Terraform: the managed-identity **name** (`id-fieldtime-prod` or `fieldtime-inactivity-job`) — must equal the DB principal created by `migrations_system` | same |
| `DB_NAME` | `fieldtime` | Terraform: `module.postgresql.database_name_1` | same |
| `DB_SSLMODE` | `require` | not set (default applies) | passed as asyncpg `ssl=`; set `disable` for a non-TLS local PG |

There is no password variable: the asyncpg password is a callable returning an Entra token (`EntraTokenProvider`, scope `https://ossrdbms-aad.database.windows.net/.default`), resolved through `DefaultAzureCredential` + `AZURE_CLIENT_ID`.

## Azure identity & messaging

| Variable | Default | Prod source | Used by |
|---|---|---|---|
| `AZURE_CLIENT_ID` | — (read by the Azure SDK, not `Config`) | Terraform: identity `client_id` | `DefaultAzureCredential` picks the right user-assigned identity |
| `SERVICEBUS_FULLY_QUALIFIED_NAMESPACE` | `""` | Terraform: `<namespace>.servicebus.windows.net` | consumers + sender; **empty ⇒ both consumers disable themselves** (warning, no crash) |
| `SERVICEBUS_QUEUE_NAME` | `raw_time_entries_queue` | Terraform: `var.main_queue_name` | `TimeEntryMessageConsumer` + `TechService` sender |
| `NOTIFICATION_QUEUE_NAME` | `notification_queue` | Terraform: `var.notification_queue_name` | `NotificationMessageConsumer`; `inactivity_check` publisher |

## HTTP servers

| Variable | Default | Prod source | Used by |
|---|---|---|---|
| `API_HOST` | `None` (all interfaces) | not set | aiohttp API bind address |
| `API_PORT` | `8080` | matches `api_worker_target_port` (ingress) | aiohttp API |
| `SWA_AUTH_ENABLED` | `true` (accepts `1/true/yes`, case-insensitive) | not set (default applies) | toggles `swa_auth_middleware`; set `false` for local development only |
| `HEALTH_HOST` | `0.0.0.0` | not set | health server bind |
| `HEALTH_PORT` | `9000` | matches `api_worker_health_port` (liveness probe) | health server |

## External integrations

| Variable | Default | Prod source | Used by |
|---|---|---|---|
| `LUCCA_API_URL` | `""` | Terraform: `var.lucca_api_url` | `LuccaClient` |
| `LUCCA_API_KEY` | `""` | Key Vault secret `LUCCA-API-KEY` via Container App secret ref | `LuccaClient` |
| `PME_API_URL` | `""` | Terraform: `var.pme_api_url` | `PMEClient` |
| `PME_API_KEY` | `""` | Key Vault secret `PME-API-KEY` | `PMEClient` |
| `PME_SERVICE_KEY` | `""` | Key Vault secret `PME-API-TOKEN` (note the name difference) | `PMEClient` |
| `ACS_ENDPOINT` | `""` | Terraform: `module.acs.acs_endpoint` | `ACSEmailClient` |
| `SENDER_EMAIL` | `""` | Terraform: `DoNotReply@<acs managed domain>` | `ACSEmailClient` |
| `MANAGER_EMAIL` | `""` | Terraform: `var.management_email` | **only** `inactivity_check` (report recipient) |

## Removed configuration

Formerly-dead configuration that has been cleaned up (kept here so old references don't confuse):

- `SYNC_INTERVAL_SECONDS` — was read into `Config` and set by Terraform but consumed by no code path; removed from both. The `asyncio.sleep(3600)` in `main.py` is a hardcoded literal.
- `MANAGER_EMAIL` on the **worker** container — removed from `apps.tf`; it remains on the inactivity *job* (`jobs.tf`), the only consumer. On the worker the email recipient comes from the queue message.

## Per-entrypoint requirements

| Entrypoint | Required beyond defaults | Optional |
|---|---|---|
| `src.main` (service) | `DB_*`, resolvable Azure credential; `SERVICEBUS_FULLY_QUALIFIED_NAMESPACE` for messaging; `LUCCA_*`/`PME_*` for planning/export routes; `ACS_ENDPOINT`+`SENDER_EMAIL` for notification emails | `API_*`, `HEALTH_*`, `SWA_AUTH_ENABLED` |
| `src.cli.auto_validate` | `DB_*`, credential | — |
| `src.cli.inactivity_check` | `DB_*`, credential, `SERVICEBUS_FULLY_QUALIFIED_NAMESPACE`, `NOTIFICATION_QUEUE_NAME`, `MANAGER_EMAIL` | — |

Cross-references: [Local Setup Tutorial](local-setup-tutorial.md) for working local combinations; [Terraform Layout](../infrastructure/terraform-layout.md) for where prod values originate; [Identity & RBAC](../infrastructure/identity-and-rbac.md) for the identity behind `AZURE_CLIENT_ID`.
