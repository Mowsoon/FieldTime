# FieldTime Documentation

Theme-based documentation; each page states its [Diátaxis](https://diataxis.fr/) role (Tutorial, How-to, Reference, Explanation) in its header.

## Architecture

- [System Overview](architecture/system-overview.md) — components, Azure resources, identities, rationale *(Explanation)*
- [Data Flow](architecture/data-flow.md) — runtime paths: ingestion, HR ops, notifications, batch jobs *(Explanation)*

## Infrastructure

- [Terraform Layout & State](infrastructure/terraform-layout.md) — roots, backends, providers, prod root mechanics *(Reference)*
- [Module Reference](infrastructure/modules-reference.md) — inputs/outputs/behavior of the 13 local modules *(Reference)*
- [Provisioning Guide](infrastructure/provisioning-guide.md) — bootstrap, secrets seeding, pipeline flow, ordering caveats *(How-to)*
- [Identity & RBAC](infrastructure/identity-and-rbac.md) — principals, role assignments, per-data-plane auth flows *(Reference)*

## Worker Service

- [Local Setup Tutorial](worker-service/local-setup-tutorial.md) — Poetry install, CI-identical quality gates, local run modes *(Tutorial)*
- [Docker Build](worker-service/docker-build.md) — image build/scan, CD pipeline *(How-to)*
- [Configuration Reference](worker-service/configuration-reference.md) — every env var, prod sources, dead config *(Reference)*
- [Internal Architecture](worker-service/architecture.md) — hexagonal layering, composition root, testing strategy *(Explanation)*

## Messaging & APIs

- [Service Bus Messaging](messaging-and-apis/servicebus-consumers.md) — queues, message contracts, settlement/failure semantics *(Reference)*
- [HTTP API](messaging-and-apis/http-api-reference.md) — all worker routes, roles, contracts, status codes *(Reference)*
- [External Clients](messaging-and-apis/external-clients.md) — Lucca, PlanningPME, ACS email: requests sent and fields consumed *(Reference)*
