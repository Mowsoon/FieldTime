# Terraform Layout & State

> **Diátaxis role: Reference** — factual description of the Terraform tree, state backends, providers, and root configuration. For step-by-step deployment see the [Provisioning Guide](provisioning-guide.md); for per-module inputs/outputs see the [Module Reference](modules-reference.md).

## Directory tree

```
terraform/
├── bootstrap/              # Root 1: state-backend storage (chicken-and-egg root)
│   ├── backend.tf          #   azurerm backend, key: boostrap.terraform.tfstate (sic)
│   ├── main.tf             #   storage account + tfstate container
│   ├── providers.tf        #   azurerm ~> 4.0
│   └── variables.tf
├── environments/
│   └── prod/               # Root 2: the entire production environment
│       ├── backend.tf      #   azurerm backend, key: prod.terraform.tfstate
│       ├── providers.tf    #   azurerm, random, azapi, azuread
│       ├── main.tf         #   (empty placeholder)
│       ├── data.tf         #   pre-existing resource group lookup
│       ├── locals.tf       #   tags, aca_jobs map
│       ├── foundation.tf   #   keyvault, acr, log_analytics, cae, acs
│       ├── databases.tf    #   postgresql
│       ├── queue.tf        #   servicebus namespace + both queues
│       ├── security.tf     #   identities + RBAC (see identity-and-rbac.md)
│       ├── apps.tf         #   worker, frontend (SWA)
│       ├── jobs.tf         #   auto-validate & inactivity-check jobs
│       ├── secrets.tf      #   SWA deployment token
│       ├── variables.tf
│       └── terraform.tfvars
└── modules/                # 13 local modules (see modules-reference.md)
```

There is a single environment (`prod`). No staging/dev root exists.

## State backends

Both roots store state in the same Azure Storage account, separate blobs:

| Root | Backend key | Notes |
|---|---|---|
| `bootstrap` | `boostrap.terraform.tfstate` | Key contains the typo "boostrap" as written — do not "fix" it without a state migration |
| `environments/prod` | `prod.terraform.tfstate` | Also injected by the pipeline via `-backend-config` (same values) |

Common backend settings: resource group `rg-fieldtime-prod`, storage account `stfieldtimetfstate`, container `tfstate`, `use_azuread_auth = true`.

The storage account itself (created by `bootstrap`) has `shared_access_key_enabled = false`, so **all** state access is Entra ID data-plane auth — no account keys, no SAS. Replication is GRS, TLS 1.2 minimum, no public nested items.

> **Chicken-and-egg**: `bootstrap/backend.tf` points at the storage account that `bootstrap/main.tf` creates. The first-ever apply cannot use this backend; see [Provisioning Guide § Step 1](provisioning-guide.md#step-1--bootstrap-the-state-backend).

## Providers & versions

| Root | Provider | Constraint | Notable config |
|---|---|---|---|
| both | `hashicorp/azurerm` | `~> 4.0` | `storage_use_azuread = true`, `resource_provider_registrations = "none"` (the pipeline SP is not allowed/expected to register RPs) |
| prod | `hashicorp/random` | `~> 3.0` | CAE name suffix |
| prod | `azure/azapi` | `~> 1.0` | SWA linked-backend + worker Easy Auth lockdown (no azurerm resources exist for them) |
| prod | `hashicorp/azuread` | `~> 3.0` | Pipeline SP lookup for the PostgreSQL Entra admin |
| prod | azurerm `features` |  | `key_vault { purge_soft_delete_on_destroy = false, recover_soft_deleted_key_vaults = true }` |

`required_version = ">= 1.5.0"`; the pipeline pins Terraform **1.8.5**. Lock files (`.terraform.lock.hcl`) are committed for both roots.

## Prod root: key mechanics

- **Resource group is not managed.** `data.tf` reads the pre-existing `rg-fieldtime-prod`; Terraform never creates or deletes it.
- **Database coordinates are plain outputs**: `DB_HOST` is `module.postgresql.server_fqdn` and `DB_PORT` a literal `5432` on every app/job — there is no database connection string or password anywhere (the server is Entra-auth-only).
- **`locals.aca_jobs`** is a map holding the full spec of both Container Apps Jobs (cron, command, CPU/memory, retry policy); `jobs.tf` only wires it to the `containerjob` module. To change a job's schedule or resources, edit this map.
- **Explicit ordering**: the worker and both jobs `depends_on` their RBAC modules, so role assignments exist before the apps try to pull images / read Key Vault at provision time.
- **Two instantiations of the `servicebus` module** share one namespace: the first creates namespace + `raw_time_entries_queue`; the second sets `create_namespace = false`, looks the namespace up via a data source to attach `notification_queue`, and carries an explicit `depends_on = [module.servicebus]` so the lookup succeeds on a from-scratch apply.

## Variables (prod)

All variables have defaults in `variables.tf`, and `terraform.tfvars` restates them explicitly (committed, non-secret). Highlights:

| Variable | Value | Consumed by |
|---|---|---|
| `project_name` | `fieldtime` | naming everywhere |
| `resource_group_name` | `rg-fieldtime-prod` | data source |
| `location` / `location-front` | `francecentral` / `westeurope` | all resources / SWA only |
| `pg_storage_mb` | `32768` | postgresql module |
| `worker_*` CPU/memory/ports | see tfvars | containerapp module |
| `lucca_api_url`, `pme_api_url` | Lucca & PlanningPME endpoints | worker env |
| `main_queue_name`, `notification_queue_name` | `raw_time_entries_queue`, `notification_queue` | servicebus modules, worker/job env |
| `management_email` | manager recipient | worker & inactivity job env |

Secrets are **never** variables: third-party keys live in Key Vault (seeded manually — see [Provisioning Guide § Prerequisites](provisioning-guide.md#prerequisites)); the database has no password at all (Entra-auth-only server).

## CI pipeline (summary)

`pipelines/azure-pipelines-tf.yml` runs on pushes/PRs touching `terraform/`: fmt-check → TFLint → Checkov (26 skipped checks listed in the `checkov_skip_checks` variable) → `plan` (OIDC via service connection `sc-terraform-FieldTime`), publishes the plan + working tree as artifact `tf-artifact`, then a gated `Apply` stage (main branch only, Azure DevOps environment `prod-infrastructure`) applies **the exact planned artifact** (`terraform apply tfplan`). Full walk-through: [Provisioning Guide](provisioning-guide.md#step-3--plan--apply-via-pipeline-normal-path).
