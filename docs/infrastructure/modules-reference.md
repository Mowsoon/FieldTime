# Terraform Module Reference

> **Diátaxis role: Reference** — inputs, outputs, and behavior of the 13 local modules under `terraform/modules/`. How they are composed: [Terraform Layout](terraform-layout.md); identity/role wiring: [Identity & RBAC](identity-and-rbac.md).

Conventions shared by all modules: `resource_group_name`, `location`, and `tags` (`map(string)`, default `{}`) inputs; no module creates a resource group. Only deviations and meaningful inputs are listed below.

## `acr` — Container Registry

Single `azurerm_container_registry`: SKU **Basic**, `admin_enabled = false` (image pulls are managed-identity only).

| Inputs | Outputs |
|---|---|
| `registry_name` | `login_server`, `acr_id` |

## `acs` — Communication Services (email)

Four resources: `azurerm_communication_service` (`acs-<project>-prod`), `azurerm_email_communication_service` (`email-<project>-prod`), an **AzureManaged** email domain (`AzureManagedDomain`), and the domain↔service association. Sending from a custom domain would require replacing the domain resource.

| Inputs | Outputs |
|---|---|
| `project_name`, `data_location` (default `"Europe"`) | `acs_id`; `acs_endpoint` (`https://<name>.communication.azure.com/`); `sender_email` = the managed domain's `from_sender_domain` (the worker prepends `DoNotReply@`) |

## `cae` — Container Apps Environment

`azurerm_container_app_environment` wired to Log Analytics. The name gets a **random 4-character suffix** (`random_string`) — the real environment name is `cae-fieldtime-prod-<xxxx>`, so don't hardcode it in scripts; resolve it by resource group.

| Inputs | Outputs |
|---|---|
| `name`, `log_analytics_workspace_id` | `id` |

## `containerapp` — generic Container App

The workhorse module (currently instantiated only for the worker).

Behavior:
- **Placeholder image**: deploys `mcr.microsoft.com/azuredocs/aci-helloworld:latest` with `lifecycle.ignore_changes` on the image — Terraform owns the app shell, the CD pipelines (`az containerapp update`) own the image. A freshly terraformed app serves hello-world until its pipeline runs.
- Revision mode `Single`; scaling hardcoded `min_replicas = 1`, `max_replicas = 3` (no scale rules — effectively 1 replica unless changed in the module).
- User-assigned identity only; the same identity authenticates the ACR `registry` block and Key Vault secret references.
- `secrets` are Key Vault references (`key_vault_secret_id` + identity), surfaced to the container via `env_variables` entries that set `secret_name` instead of `value`.
- `probes` list is filtered by `type` into `liveness_probe` / `readiness_probe` blocks.
- Ingress (when `ingress_enabled`) is **external**, HTTPS-only, 100% traffic to latest revision.

| Inputs | Outputs |
|---|---|
| `app_name`, `cae_id`, `cpu`, `memory`, `acr_login_server`, `identity_id`, `ingress_enabled` (default `false`), `target_port` (default `null`), `secrets` (default `[]`), `env_variables` (default `[]`), `probes` (default `[]`) | `container_app_id`, `principal_id` |

## `containerjob` — generic Container Apps Job

Same identity/registry/secret/env/image-placeholder patterns as `containerapp`, including `ignore_changes` on image. Job images are updated by the worker pipeline's CD stage (`az containerapp job update`) alongside the app — see [Docker Build § The pipeline](../worker-service/docker-build.md#the-pipeline-pipelinesazure-pipelines-workeryml).

Trigger is either `Schedule` (cron + parallelism) or `Manual` (parallelism + completion count), selected by `trigger_type`.

| Inputs (beyond common) | Defaults |
|---|---|
| `trigger_type` | `"Schedule"` |
| `cron_expression` | `"0 2 * * *"` |
| `parallelism` / `replica_completion_count` | `1` / `1` |
| `replica_timeout_in_seconds` | `1800` |
| `replica_retry_limit` | `0` |
| `image` | hello-world placeholder |
| `command` | `[]` |

No outputs. Actual job specs come from `locals.aca_jobs` in the prod root.

## `identity` — User-Assigned Managed Identity

One `azurerm_user_assigned_identity`.

| Inputs | Outputs |
|---|---|
| `identity_name` | `id` (resource ID, for `identity_ids`), `principal_id` (for RBAC), `client_id` (for `AZURE_CLIENT_ID` env), `name` (used as the PostgreSQL login name) |

## `keyvault` — Key Vault

Standard SKU, **RBAC authorization** (no access policies), **purge protection enabled** (deletion requires waiting out retention; the provider is configured not to purge on destroy).

| Inputs | Outputs |
|---|---|
| `key_vault_name` | `key_vault_id`, `key_vault_uri` (used to compose `…/secrets/<NAME>` references in `apps.tf`) |

## `log_analytics` — Log Analytics workspace

`<app_name>-law`, PerGB2018, 30-day retention.

| Inputs | Outputs |
|---|---|
| `app_name` | `log_analytics_id` |

## `postgresql` — Flexible Server

- Server: version **15** (default), SKU default `B_Standard_B1ms`, **Entra ID auth only** — `password_auth_enabled = false`, and the module takes no admin username/password inputs. There is no local administrator account; all access is token-based.
- `azure.extensions = POSTGIS` server configuration.
- Firewall rule `AllowAzureServices` (`0.0.0.0`–`0.0.0.0`) — open to all Azure services, flagged in [System Overview](../architecture/system-overview.md#known-observations--points-to-confirm).
- One database named after `project_name` (`fieldtime`), UTF8 / `en_US.utf8`.
- **Entra admin = the executing principal**: `azurerm_client_config` → `azuread_service_principal` lookup makes whichever SP runs Terraform (the pipeline's `sc-terraform-FieldTime` connection) the server's AD administrator. This is what lets the DB migration pipeline create Entra principals later, and it is the only administrative path into the server. Running this module as a user rather than an SP would fail the SP lookup.
- `lifecycle.ignore_changes` on `zone` and HA standby zone (Azure moves these).

| Inputs | Outputs |
|---|---|
| `server_name`, `project_name`, `pg_version` (default `"15"`), `storage_mb` (default `32768`), `sku_name` (default `"B_Standard_B1ms"`) | `server_fqdn`, `database_name_1` |

## `rbac` — role-assignment set

`azurerm_role_assignment` fan-out: one principal, a map of `{name → {role_definition_name, scope}}`. No outputs; consumers use `depends_on` on the whole module.

## `servicebus` — namespace and/or queue

Dual-mode via `create_namespace` (default `true`):
- `true`: creates the namespace — **Standard** SKU, `local_auth_enabled = false` (Entra-only, no connection strings), TLS 1.2 — plus one queue.
- `false`: looks up the existing namespace with a data source and only creates the queue.

Queues have `batched_operations_enabled = true`; everything else is default (no sessions, default TTL/lock, default max delivery count).

Each queue also gets an `azurerm_monitor_metric_alert` on `DeadletteredMessages > 0` (severity 1, 5-minute frequency/window, `EntityName` dimension scoped to the queue). Pass `dlq_alert_action_group_id` to notify an action group (the prod root wires `azurerm_monitor_action_group.ops`, emailing `var.alerts_email`); with `null` the alert is still created but fires silently (portal-visible only).

| Inputs | Outputs |
|---|---|
| `namespace_name`, `queue_name`, `create_namespace`, `dlq_alert_action_group_id` (default `null`) | `servicebus_namespace_id`, `servicebus_namespace_name`, `queue_id` |

## `swa` — Static Web App + linked backend + backend lockdown

- `azurerm_static_web_app`, **Standard** tier (required for linked backends), `ignore_changes` on `repository_url`/`repository_branch` (deployment is token-based, not GitHub-linked).
- `azapi_resource` `Microsoft.Web/staticSites/linkedBackends@2022-09-01` named `worker-backend` links `backend_resource_id` (the worker Container App) as the `/api` backend.
- `azapi_resource` **`backend_auth_lockdown`** (`Microsoft.App/containerApps/authConfigs@2024-03-01`, name `current`, applied *on the worker* via `parent_id = backend_resource_id`): enables Container Apps Easy Auth with `unauthenticatedClientAction = Return401` and the `azureStaticWebApps` identity provider registered to this SWA's default hostname. Net effect: the worker's public FQDN rejects any request not proxied through the SWA — closing the direct-access bypass. Depends on the linked-backend resource.

| Inputs | Outputs |
|---|---|
| `project_name`, `backend_resource_id` | `api_key` (sensitive; persisted to Key Vault as `SWA-DEPLOYMENT-TOKEN` for the frontend pipeline) |

## Known module-level footguns

1. **Filename typos** exist and are harmless but grep-hostile: `acr/ouputs.tf`, `cae/ouputs.tf`, `log_analytics/variable.tf`.
2. **`containerapp` scaling is fixed** at 1–3 replicas inside the module; sizing via variables only covers CPU/memory.
