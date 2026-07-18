# How to Provision the FieldTime Infrastructure

> **Diátaxis role: How-to** — ordered steps to stand up (or re-stand-up) the production environment. Background on the layout and state: [Terraform Layout](terraform-layout.md); module behavior: [Module Reference](modules-reference.md).

## Prerequisites

Created **outside** this repository — Terraform will fail or deploy a broken environment without them:

1. **Resource group** `rg-fieldtime-prod` in `francecentral` (both roots only `data`-reference it).
2. **Azure DevOps service connection** `sc-terraform-FieldTime` (workload identity federation / OIDC — the pipeline exports `ARM_USE_OIDC=true` and never uses secrets). Its service principal needs rights to deploy everything in the RG and to assign roles, since `security.tf` creates role assignments.
3. **Custom ACS email-sender role definition** (ID anonymized as `00000000-0000-0000-0000-000000000000`). `security.tf` only *reads* it (`data "azurerm_role_definition"`); if it doesn't exist in the subscription, plan fails. (Its creation was deliberately moved out of this repo.)
4. **Azure DevOps environment** `prod-infrastructure` (approval gate for the Apply stage).
5. **Key Vault secrets seeded manually** after the vault exists but before the worker can start correctly: `LUCCA-API-KEY`, `PME-API-KEY`, `PME-API-TOKEN`. Terraform manages only `SWA-DEPLOYMENT-TOKEN`.

> Items 2 and 3 are Entra ID / permission concerns administered at the tenant/subscription level, outside this repository.

For any **local** run: Terraform ≥ 1.5 (pipeline uses 1.8.5), Azure CLI logged in, and Entra data-plane access to the state storage account (e.g. `Storage Blob Data Contributor` on `stfieldtimetfstate` — account keys are disabled, so RBAC is the only way in). Note that a local `terraform apply` of the prod root as a *user* principal will fail in the `postgresql` module, which looks up the executing principal as a **service principal** for the Entra DB admin — plan/validate locally, apply via pipeline.

## Step 1 — Bootstrap the state backend

`terraform/bootstrap` creates the state storage account `stfieldtimetfstate` + `tfstate` container, but its own `backend.tf` points at that same account. First-ever run therefore needs a two-pass dance (standard Terraform bootstrap; the repo does not script it):

```bash
cd terraform/bootstrap
terraform init -backend=false
terraform apply                              # creates the storage account (local state)
terraform init -migrate-state                # move local state into the new backend
```

Subsequent runs `terraform init` normally. Bootstrap is not covered by any pipeline — it is a manual, once-per-subscription operation.

## Step 2 — Seed out-of-band secrets

Once `kv-fieldtime-prod` exists (first prod apply creates it — see note below), seed:

```bash
az keyvault secret set --vault-name kv-fieldtime-prod --name LUCCA-API-KEY --value '<lucca key>'
az keyvault secret set --vault-name kv-fieldtime-prod --name PME-API-KEY   --value '<pme key>'
az keyvault secret set --vault-name kv-fieldtime-prod --name PME-API-TOKEN --value '<pme service token>'
```

> Chicken-and-egg on first apply: `apps.tf` references these secret URIs. Key Vault secret references on Container Apps are resolved at runtime/revision activation, but expect the worker to be unhealthy until the secrets exist. Practical order: apply → seed secrets → restart revisions (or just run the CD pipelines, which create new revisions anyway).

## Step 3 — Plan & apply via pipeline (normal path)

`pipelines/azure-pipelines-tf.yml`, triggered by any push/PR touching `terraform/`:

| Stage | What runs | Gate |
|---|---|---|
| `ValidateAndPlan` | `terraform fmt -check -recursive` → TFLint → Checkov (skip list in pipeline vars) → `init` (backend via `-backend-config`) → `validate` → `plan -out=tfplan`; publishes the whole `terraform/` tree + plan as artifact `tf-artifact` (provider binaries stripped) | none — runs on PRs too |
| `Apply` | re-init in the downloaded artifact, `terraform apply -input=false tfplan` — applies **exactly the reviewed plan**, not a re-plan | `main` branch only **and** approval on environment `prod-infrastructure` |

OIDC wiring: both stages run inside `AzureCLI@2` with `addSpnToEnvironment: true`, exporting `ARM_CLIENT_ID`/`ARM_OIDC_TOKEN`/`ARM_TENANT_ID` for the azurerm provider. No state or plan secrets touch pipeline variables.

Only `terraform/environments/prod` is planned/applied (`tf_working_dir`); the pipeline never touches `bootstrap`.

## Step 4 — Deploy real workloads

Terraform deploys the container apps and jobs with a **hello-world placeholder image** and thereafter ignores image changes ([Module Reference § containerapp](modules-reference.md#containerapp--generic-container-app)). A working environment additionally requires, in order:

1. **Database migrations** — `azure-pipelines-db.yml` (system migrations create the Entra principals `id-fieldtime-prod` and `fieldtime-inactivity-job` via `pgaadauth_create_principal`, then the app schema/grants). Must run before the worker can connect. The pipeline SP is the server's only administrative principal — password auth is disabled server-wide.
2. **Worker image** — `azure-pipelines-worker.yml` (CI → build/scan → `az containerapp update` on the app and jobs).
3. **Frontend** — `azure-pipelines-frontend.yml` (build → deploy to SWA using the `SWA-DEPLOYMENT-TOKEN` secret Terraform wrote to Key Vault).

## Known ordering caveats

- **First apply vs. seeded secrets**: see Step 2 note.
- **CAE name suffix is random** (`cae-fieldtime-prod-<4 chars>`): scripts must discover it, never hardcode.
- **Destroy is intentionally hard**: Key Vault purge protection is enabled and the provider won't purge on destroy; recreating a same-named vault inside the retention window requires recovery (`recover_soft_deleted_key_vaults = true` handles this).

## Changing common things

| Change | Where |
|---|---|
| Job schedule / resources / command | `locals.aca_jobs` in `terraform/environments/prod/locals.tf` |
| App CPU/memory/ports | `terraform.tfvars` |
| New Key Vault-backed env var on the worker | `apps.tf` (`secrets` + `env_variables` blocks) — seed the secret first |
| New role for an identity | `security.tf` `role_assignments` maps — see [Identity & RBAC](identity-and-rbac.md) |
| Queue names | `terraform.tfvars` — but names are also baked into worker defaults (`services/worker/src/config.py`) |
