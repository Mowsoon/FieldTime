# Worker Local Setup Tutorial

> **Diátaxis role: Tutorial** — from a fresh clone to running the full test/quality suite and (optionally) the service itself. What the pieces are: [Worker Architecture](architecture.md); every env var: [Configuration Reference](configuration-reference.md).

## What you'll end up with

- A Poetry-managed virtualenv with all runtime + dev dependencies.
- The exact CI quality gates (format, lint, SAST, dependency audit, tests at 100% branch coverage) passing locally.
- An understanding of what a local *run* of the service can and cannot do without Azure.

## Prerequisites

- **Python 3.12** (`pyproject.toml` requires `^3.12`; CI pins 3.12).
- **Poetry 1.8.3** — the version pinned by both CI and the Dockerfile:

  ```bash
  curl -sSL https://install.python-poetry.org | POETRY_VERSION=1.8.3 python3 -
  poetry self add "poetry-plugin-export==1.8.0"   # needed for the pip-audit step
  ```

- Azure CLI, only if you intend to run the service against real Azure resources (step 5).

## Step 1 — Install dependencies

```bash
cd services/worker
poetry install          # runtime + dev groups; package-mode is false (no self-install)
```

`poetry.lock` is committed — never `poetry update` casually; the lock is what CI and the Docker build install.

## Step 2 — Run the tests

```bash
poetry run pytest --cov
```

This is the CI command verbatim. Expect it to pass entirely offline: the suite (under `tests/`, mirroring `src/`) uses fakes for the repository/email ports — no database, Service Bus, or network is touched. Coverage is **branch coverage with `fail_under = 100`** (only `src/main.py` and `src/config.py` are exempt) — if your change adds an untested branch, this command fails exactly as CI would.

## Step 3 — Run the quality gates

The same four gates as the `PythonCI` stage, in the same order:

```bash
poetry run black --check .          # formatting (line length 100); drop --check to fix
poetry run flake8 .                 # lint, max-complexity 10; tests/ excluded
poetry run bandit -c pyproject.toml -r src    # SAST (checks B101–B107)
poetry export --only main --without-hashes -f requirements.txt -o requirements.txt
poetry run pip-audit -r requirements.txt      # CVE audit of runtime deps
```

All green here ⇒ the `PythonCI` pipeline stage will pass.

## Step 4 — Understand what a local run needs

`python -m src.main` unconditionally does two things before anything else:

1. Creates a `DefaultAzureCredential` — some credential source must resolve (`az login` is the usual one locally).
2. Opens an asyncpg pool using an **Entra token as the password** ([`entra_auth.py`](architecture.md#the-composition-root-srcmainpy)) — designed for Azure Database for PostgreSQL. A vanilla local PostgreSQL will not validate such a token; it only works locally if your server effectively ignores passwords (e.g. `trust` auth) while you still have a resolvable Azure credential for step 1.

There is **no docker-compose or dev harness in the repo** — a fully-offline run is not a supported path today. The two realistic modes are below.

## Step 5a — Partial local run (API + DB only)

The Service Bus consumers disable themselves with a warning when the namespace env var is empty, so you can run the HTTP API against a database without any Azure messaging:

```bash
az login
export DB_HOST=localhost DB_PORT=5432 DB_USER=postgres DB_NAME=fieldtime
export DB_SSLMODE=disable                    # local PG usually has no TLS
export SERVICEBUS_FULLY_QUALIFIED_NAMESPACE= # empty ⇒ consumers stay off
export SWA_AUTH_ENABLED=false                # no SWA proxy locally ⇒ /api/* would 401
poetry run python -m src.main
```

- API: `http://localhost:8080`, interactive OpenAPI UI at `http://localhost:8080/api/v1/docs`.
- Health: `http://localhost:9000/health`.
- The database must have the `api` schema — apply `database/migrations_app/` first.
- With `SWA_AUTH_ENABLED=true` (the default) you must instead send a base64-encoded `X-MS-CLIENT-PRINCIPAL` header with suitable `userRoles` on every `/api/*` call.
- Caveat on the write path: `main.py` always constructs the `ServiceBusClient` and queue sender, even with an empty namespace. Construction is lazy in the SDK, so this typically surfaces as a failure on the first `POST /api/v1/tech/field/time-entry` publish, not at startup. Read endpoints are unaffected; for a working write path point `SERVICEBUS_FULLY_QUALIFIED_NAMESPACE` at a real (dev) namespace.

## Step 5b — Local run against real Azure resources

With `az login` as an identity that has the data-plane roles listed in [Identity & RBAC](../infrastructure/identity-and-rbac.md), export the full production-shaped environment (namespace FQDN, queue names, ACS endpoint, Lucca/PME URLs and keys) per the [Configuration Reference](configuration-reference.md), and run the same command. Access to those resources — and any Entra role you might lack — is administered at the tenant level, outside this repository.

## Step 6 — Run the job entrypoints

Same environment rules, different modules — these are exactly what the Container Apps Jobs execute:

```bash
poetry run python -m src.cli.auto_validate
poetry run python -m src.cli.inactivity_check   # needs SERVICEBUS_* + MANAGER_EMAIL too
```

## Next steps

- Build and scan the container the way CI does: [Docker Build](docker-build.md).
- Endpoint and message contracts: [HTTP API](../messaging-and-apis/http-api-reference.md) and [Service Bus Messaging](../messaging-and-apis/servicebus-consumers.md) references.
