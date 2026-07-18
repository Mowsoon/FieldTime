# Service Bus Messaging Reference

> **Diátaxis role: Reference** — queues, message contracts, producers, consumers, and failure semantics. Why ingestion is asynchronous: [Data Flow](../architecture/data-flow.md); infrastructure side (namespace, RBAC): [Module Reference](../infrastructure/modules-reference.md#servicebus--namespace-andor-queue), [Identity & RBAC](../infrastructure/identity-and-rbac.md).

Namespace `sb-fieldtime-prod` (Standard, Entra-only — `local_auth_enabled = false`, TLS 1.2). Queues are near-default: batched operations enabled, no sessions, default lock duration / TTL / max delivery count. All message bodies are UTF-8 JSON; the schema authority is `src/domain/models.py` (the same Pydantic classes validate on both ends).

## Queue: `raw_time_entries_queue`

| | |
|---|---|
| Producer | `TechService` (worker API) via a long-lived `ServiceBusSender` created in `main.py` |
| Consumer | `TimeEntryMessageConsumer` (`src/infrastructure/messaging/servicebus_consumer.py`) — same worker process |
| Env vars | `SERVICEBUS_FULLY_QUALIFIED_NAMESPACE`, `SERVICEBUS_QUEUE_NAME` |

Two message types share this queue, discriminated **structurally** by the consumer:

> A payload containing the key `interventions` **and** (`is_incremental` or `home_departure_hour`) → `ManualTimeAdjustmentMessage`; anything else → `TimeEntryCreate`.
>
> In practice discrimination rests on `interventions` + `is_incremental`, which `submit_time_adjustment` always includes (`model_dump_json` emits every field).

### `TimeEntryCreate` (punch event)

Produced by `TechService.submit_time_entry` (from `POST /api/v1/tech/field/time-entry`):

```json
{
  "email": "tech@example.com",
  "event_type": "DEPART_MAISON | ARRIVEE_SITE | DEPART_SITE | ARRIVEE_MAISON",
  "timestamp": "<UTC ISO-8601, set server-side at publish time>",
  "longitude": 0.0,
  "latitude": 0.0,
  "project_id": "P12345"
}
```

- `timestamp` is **not** client-supplied — the service stamps `datetime.now(timezone.utc)` when publishing.
- `longitude`/`latitude` are **hardcoded to 0.0** by the producer. `FieldTimeEntryRequest` (the HTTP DTO) carries no coordinates, yet `api.raw_events.location` is a `NOT NULL` PostGIS point — every ingested event is currently stored at (0, 0). Flagged as an observation; either coordinates should enter the HTTP contract or the column's purpose should be revisited.
- Consumer side: validated as `TimeEntryCreate` (where `event_type` is a free string; the enum `RawEventType` documents expected values) then `TechRepository.log_time_entry` → `api.raw_events` + timesheet generation.

### `ManualTimeAdjustmentMessage` (day adjustment form)

Produced by `TechService.submit_time_adjustment` (from `POST /api/v1/tech/field/time-adjustment`) — serialized with `model_dump_json()`, so this one *is* the Pydantic schema verbatim:

```json
{
  "email": "tech@example.com",
  "is_incremental": false,
  "date": "2026-07-16",
  "home_departure_hour": "2026-07-16T07:30:00Z",
  "home_arrival_hour": "2026-07-16T17:45:00Z",
  "interventions": [
    { "project_id": "P12345", "arrival_hour": "…", "departure_hour": "…" }
  ]
}
```

Consumer side: `TechRepository.log_time_adjustment`.

### Producer-side guard and lock race

Both producers first call `check_day_locked_for_tech(email, date)`; a locked (HR-validated) day raises `PermissionError` → the HTTP layer returns **403** and nothing is published.

The check races with consumption: HR can lock the day *after* the 202 but *before* the consumer processes the adjustment. In that case `log_time_adjustment` raises `ValidatedEventMutationError` (the repository re-checks the lock), and the consumer **completes** the message (business rule enforced, not a system failure) while publishing an `AdjustmentRejectedMessage` to `notification_queue` so the technician is emailed about the rejection.

## Queue: `notification_queue`

| | |
|---|---|
| Producers | `job-inactivity-check` (`src/cli/inactivity_check.py`, dedicated identity, send-only on this queue); `TimeEntryMessageConsumer` (rejection notices, via a sender created in `main.py`) |
| Consumer | `NotificationMessageConsumer` (`src/infrastructure/messaging/notification_consumer.py`) — worker process |
| Env vars | `SERVICEBUS_FULLY_QUALIFIED_NAMESPACE`, `NOTIFICATION_QUEUE_NAME` |

Two message types share this queue, discriminated structurally: a payload containing `inactive_technicians` → `InactivityReportMessage`; anything else → `AdjustmentRejectedMessage`.

### `InactivityReportMessage`

```json
{
  "recipient": "<MANAGER_EMAIL>",
  "subject": "Weekly Inactivity Report",
  "inactive_technicians": ["a@example.com", "b@example.com"],
  "generated_at": "2026-07-13T06:00:12+00:00"
}
```

`recipient` and `inactive_technicians` entries are validated as `EmailStr`. The producer skips publishing entirely when the inactive list is empty. Consumer side: `build_report_bodies` renders a French plain-text + HTML pair, sent via [`ACSEmailClient`](external-clients.md#azure-communication-services-email) to `recipient`; the email is only marked processed after ACS reports `Succeeded`.

### `AdjustmentRejectedMessage`

Published by the time-entry consumer when a `ManualTimeAdjustmentMessage` hits a day locked between enqueue and consumption (see the lock race above):

```json
{
  "recipient": "tech@example.com",
  "date": "2026-07-16",
  "reason": "Day 2026-07-16 locked by HR validation.",
  "occurred_at": "2026-07-16T08:00:00+00:00"
}
```

Consumer side: `build_rejection_bodies` renders a French plain-text + HTML pair sent to the technician (`recipient`), subject `Ajustement de temps du <date> refusé`.

## Consumer runtime behavior (both consumers)

The two consumer classes are structurally identical:

- **Lifecycle**: `start()` no-ops with a warning if namespace or queue name is empty (this is the local-dev off switch); otherwise spawns a single `asyncio.Task` running the consume loop. `stop()` cancels and awaits the task (wired to the aiohttp app's `on_cleanup`).
- **Credential**: each consumer creates its **own** `DefaultAzureCredential` inside its loop (independent of the one in `main.py`).
- **Receive loop**: `async for message in receiver` over a fresh `ServiceBusClient`/receiver context per iteration of the outer loop. On `ServiceBusError` or any unexpected exception, the loop logs and sleeps **5 s**, then reconnects — the consumer never dies from transient faults.
- **Settlement**:

| Outcome | Trigger | Effect |
|---|---|---|
| `complete_message` | Handler succeeded; **or** (time-entry consumer only) `ValidatedEventMutationError` — business rule enforced, rejection notice queued | Message removed |
| `dead_letter_message` (reason `ProcessingError`) | Time-entry consumer: `JSONDecodeError`, `ValidationError`, `TypeError`, `ValueError`, `KeyError`, `PermissionError`. Notification consumer: `JSONDecodeError`, `ValidationError`, `TypeError`, `KeyError` | Poison message parked in the DLQ with the exception text; **no retry** |
| `abandon_message` | Any other exception (DB down, ACS failure, …) | Redelivery until the queue's max delivery count, then automatic dead-lettering by Service Bus |

**DLQ monitoring**: the `servicebus` Terraform module provisions an `azurerm_monitor_metric_alert` per queue (`DeadletteredMessages > 0`, 5-minute window, `EntityName` dimension), notifying the `ag-fieldtime-ops-prod` action group (email `var.alerts_email`). There is still no replay tooling in the repo — dead-lettered messages are inspected/resubmitted through Azure tooling.

## Delivery guarantees in practice

- At-least-once end to end: the DB write happens before `complete_message`, so a crash between the two yields a redelivery and a second write attempt. Whether replays are idempotent depends on the repository/DB constraints (e.g. `V1.3__add_unique_constraint_to_timesheets.sql`) — see the database docs.
- Ordering is not guaranteed (no sessions); the timesheet generation logic works from timestamps, not arrival order.
- Email sends are at-least-once as well: an ACS success followed by a crash before settlement re-sends the report on redelivery.
