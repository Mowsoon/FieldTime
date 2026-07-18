# Identity & RBAC Reference

> **Diátaxis role: Reference** — every principal in the system and exactly what it can do, from `terraform/environments/prod/security.tf`, the module sources, and `database/migrations_system/`. Rationale for the split: [System Overview § Why this shape](../architecture/system-overview.md#why-this-shape).
>
> **Ownership**: Entra ID administration and permission management (grants to the pipeline SP, custom role definitions, SWA role assignment, group/claims mapping) are tenant-level concerns managed outside this repository; this page documents only what the code itself defines or consumes.

## Principals

| Principal | Kind | Created by |
|---|---|---|
| `id-fieldtime-prod` | User-assigned managed identity | `module.identity` (`security.tf`) |
| `fieldtime-inactivity-job` | User-assigned managed identity | `module.identity_inactivity_job` (`security.tf`) |
| Pipeline SP (service connection `sc-terraform-FieldTime`) | Entra service principal (OIDC) | Azure DevOps, outside the repo |

## Azure RBAC — `id-fieldtime-prod` (main app identity)

Attached to: `ca-fieldtime-worker-prod`, `job-auto-validate`.

| Assignment key | Role | Scope |
|---|---|---|
| `acr_pull` | `AcrPull` | ACR `acrfieldtimeprod` |
| `kv_secrets_user` | `Key Vault Secrets User` | `kv-fieldtime-prod` |
| `sb_namespace_sender` | `Azure Service Bus Data Sender` | **namespace** `sb-fieldtime-prod` (all queues) |
| `sb_namespace_receiver` | `Azure Service Bus Data Receiver` | **namespace** `sb-fieldtime-prod` (all queues) |
| `acs_email_sender` | Custom role, definition ID `00000000-0000-0000-0000-000000000000` (resolved by data source at plan time; must pre-exist) | ACS `acs-fieldtime-prod` |

## Azure RBAC — `fieldtime-inactivity-job`

Attached to: `job-inactivity-check` only.

| Assignment key | Role | Scope |
|---|---|---|
| `acr_pull` | `AcrPull` | ACR `acrfieldtimeprod` |
| `sb_queue_sender` | `Azure Service Bus Data Sender` | **queue** `notification_queue` only |

Deliberate absences: no Key Vault access (the job takes no secrets — its env is host/user/queue names only), no Service Bus receive, no ACS. The job can enqueue its report and nothing else on the messaging plane.

## Pipeline service principal

- Deploys all infrastructure (Terraform via OIDC; the management-plane grant is administered at the tenant level, outside this repository — see [Provisioning Guide § Prerequisites](provisioning-guide.md#prerequisites)).
- Is registered as the **PostgreSQL Entra administrator** by the `postgresql` module (`azurerm_postgresql_flexible_server_active_directory_administrator`, principal resolved from the executing client via `azuread` data source). This is what allows the DB pipeline to run `pgaadauth_create_principal` (below).
- Needs Entra data-plane access to `stfieldtimetfstate` for state (shared keys disabled).

## How identity flows into each data plane

### PostgreSQL

Password-less flow, wired end-to-end:

1. `database/migrations_system/V1.1` / `V1.2` (run by the DB pipeline as the Entra admin) execute `pgaadauth_create_principal('<identity name>', false, false)` — creating PostgreSQL roles **named exactly like the managed identities**: `id-fieldtime-prod` and `fieldtime-inactivity-job`.
2. Terraform sets `DB_USER = module.identity.name` (the identity *name*, which equals the DB role name) and `AZURE_CLIENT_ID = <identity client_id>` on each app/job.
3. At runtime `EntraTokenProvider` (`services/worker/src/infrastructure/db/entra_auth.py`) fetches a token via `DefaultAzureCredential` (which picks the UAI through `AZURE_CLIENT_ID`) and passes it as the asyncpg password.
4. In-database privileges are granted per role by `database/migrations_app/V1.6__Grants_To_Worker.sql` and `V1.7__Grants_To_Inactivity_Job.sql` (schema-level detail belongs to the database docs).

The server is fully **secretless**: `password_auth_enabled = false`, no administrator login/password inputs exist on the module, and the only administrative principal is the Entra admin (the pipeline SP). Server firewall: `AllowAzureServices` (0.0.0.0) — see the [flagged observation](../architecture/system-overview.md#known-observations--points-to-confirm).

### Service Bus

Namespace has `local_auth_enabled = false`: SAS/connection strings are impossible; every producer/consumer authenticates with Entra + the RBAC rows above. The worker code creates `ServiceBusClient(fully_qualified_namespace, credential=DefaultAzureCredential())` — no secret material involved.

### Key Vault

Vault uses **RBAC authorization** (no access policies). Container Apps resolve `key_vault_secret_id` references using `id-fieldtime-prod` (`Key Vault Secrets User`). The frontend pipeline reads `SWA-DEPLOYMENT-TOKEN` via the pipeline SP (`AzureKeyVault@2` task).

### ACR

`admin_enabled = false`; both identities hold `AcrPull`, and the `registry` block on apps/jobs pins the pull identity explicitly.

### ACS email

The worker's `ACSEmailClient` authenticates with the shared `DefaultAzureCredential`; authorization comes from the custom role on the ACS scope. The custom role's permission content is **not defined in this repository** (only its definition ID, anonymized here as `00000000-0000-0000-0000-000000000000`); its definition is managed at the subscription level, outside this repo.

## SWA application roles (user-facing authorization)

Distinct from Azure RBAC — these are Static Web Apps auth roles evaluated per HTTP route (`services/frontend/staticwebapp.config.json`):

| Role | Granted how | Grants access to |
|---|---|---|
| `anonymous` / `authenticated` | Built-in (Entra ID login at `/.auth/login/aad`) | Static assets; `authenticated` additionally: `/api/v1/tech/*`, `/api/v1/hr/planning` |
| `fieldtime_rh` | Custom role — assignment (invitations / identity-provider claims mapping) is managed at the tenant level, outside this repo | Everything else under `/api/*` (HR CRUD, exports, purge) |

## Trust boundaries worth knowing

- The worker's ingress is externally enabled (module hardcode), but direct access to its FQDN is blocked by **two layers**: (1) the Easy Auth lockdown (`backend_auth_lockdown` authConfig in `terraform/modules/swa/main.tf` — `unauthenticatedClientAction = Return401`, `azureStaticWebApps` provider registered to the SWA hostname), and (2) the in-process `swa_auth_middleware` (`services/worker/src/infrastructure/auth/swa_auth.py`, toggled by `SWA_AUTH_ENABLED`, default on), which mirrors the SWA route/role rules against the `X-MS-CLIENT-PRINCIPAL` header and returns 401/403 itself.
- The two Service Bus consumers in the worker and the aiohttp API share one process and one identity; queue-level isolation exists only for the inactivity job's identity.
