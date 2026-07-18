# How to Build & Ship the Worker Image

> **Diátaxis role: How-to** — build the image locally, reproduce the CI scan, and understand the CD path to Azure Container Apps. Image internals context: [Worker Architecture](architecture.md); runtime env: [Configuration Reference](configuration-reference.md).

## Build locally

```bash
cd services/worker
docker build -t fieldtime-worker:dev .
```

The Dockerfile (`services/worker/Dockerfile`) is a two-stage build:

| Stage | Base | Does |
|---|---|---|
| `builder` | `python:3.12-slim-bookworm` | Installs Poetry **1.8.3**, `poetry install --only main` into an in-project `.venv` (deps first for layer caching, then `src/`) |
| runtime | `python:3.12-slim-bookworm` | `apt upgrade` (CVE hygiene), copies `.venv` + `src` owned by UID/GID 1000, runs as non-root `workeruser`, `CMD ["python", "-m", "src.main"]` |

`.dockerignore` excludes tests, caches, and the Dockerfile itself — the image contains only `src/` and the venv. Dev dependencies are never installed in the image.

Run it (same env rules as a [local run](local-setup-tutorial.md#step-4--understand-what-a-local-run-needs)):

```bash
docker run --rm -p 8080:8080 -p 9000:9000 \
  -e DB_HOST=host.docker.internal -e DB_SSLMODE=disable -e SWA_AUTH_ENABLED=false \
  -e SERVICEBUS_FULLY_QUALIFIED_NAMESPACE= \
  fieldtime-worker:dev
```

> The image defines no Docker `HEALTHCHECK` (one existed historically but probed the wrong port and was removed — Azure Container Apps ignores Dockerfile healthchecks anyway). Health monitoring is Terraform's liveness probe on `:9000/health`.

## Reproduce the CI scan

The `DockerCI` stage gate is Trivy, HIGH/CRITICAL only, failing the build on findings that have fixes:

```bash
trivy image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed \
  --ignorefile services/worker/.trivyignore fieldtime-worker:dev
```

`.trivyignore` exists but is currently **empty** — no suppressed CVEs.

## The pipeline (`pipelines/azure-pipelines-worker.yml`)

Triggered by pushes/PRs to `main` touching `services/worker/`. Three sequential stages:

1. **PythonCI** — two parallel jobs on Python 3.12 / Poetry 1.8.3: (a) Black check → Flake8 → Bandit → `poetry export` + pip-audit; (b) `pytest --cov` (fails under 100% branch coverage). Identical commands to the [local gates](local-setup-tutorial.md#step-3--run-the-quality-gates).
2. **DockerCI** — `docker build` tagged `acrfieldtimeprod.azurecr.io/fieldtime-worker:$(Build.BuildId)` → Trivy scan (as above) → `az acr login` + push. Auth is the same OIDC service connection as Terraform (`sc-terraform-FieldTime`).
3. **CD** — two steps:
   - `az containerapp update --name ca-fieldtime-worker-prod --image <new tag>`, then `az containerapp job update` for each job in `$(aca_job_names)` (`job-auto-validate`, `job-inactivity-check`) — this is the counterpart of Terraform's `ignore_changes` on the image ([Module Reference](../infrastructure/modules-reference.md#containerapp--generic-container-app)): the pipeline owns the running images, Terraform owns everything else. App and jobs run the same image, so one tag update covers all three.
   - **ACR retention**: deletes all tags except `latest`, the 5 most recent, and any tag currently active on the Container App **or either job**.

There is no approval gate on the worker CD (unlike Terraform's `prod-infrastructure` environment): a merged change to `services/worker/` that passes CI deploys straight to production.

> On a **fresh environment**, the app and jobs serve the hello-world placeholder image ([provisioning guide](../infrastructure/provisioning-guide.md)) until the worker pipeline's CD stage runs once.
