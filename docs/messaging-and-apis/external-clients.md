# External Client Reference (Lucca, PlanningPME, ACS)

> **Diátaxis role: Reference** — the three outbound integrations in `src/infrastructure/clients/`, exactly as implemented. **Scope caveat**: the full Lucca and PlanningPME API contracts are not defined in this repository; this page documents only the requests the clients send and the response fields the domain parsers actually consume. For anything beyond that, consult the vendors' API documentation.

All three clients are constructed once in `main.py` from [configuration](../worker-service/configuration-reference.md#external-integrations). The Lucca/PME clients open a fresh `aiohttp.ClientSession` per call and raise on non-2xx (`raise_for_status`) — failures propagate to `HRService` and surface as HTTP 500s; there is no retry/backoff/circuit-breaker layer.

## Lucca HR (`lucca_client.py`)

Used by `HRService.get_planning` and `export_excel_timesheet` to fetch leave periods.

| | |
|---|---|
| Base URL | `LUCCA_API_URL` (prod: `https://acme.ilucca.net/api/v3`) |
| Auth | Header `Authorization: lucca application=<LUCCA_API_KEY>` |
| Call | `GET /leavePeriods` |

Query parameters sent:

- `startsOn=between,<start>,<end>` (ISO dates)
- `fields=id,ownerId,owner[name,mail],startsOn,endsOn,leaves[date,isAm,isActive,cancellationDate,leaveAccount[name]]`
- `owner.mail=<email lowercased>` (when filtering by technician)

Response fields consumed (`LuccaScheduleParser.parse`): items are read from `data.items` (or a bare list); per item, each `leaves[]` entry contributes when `isActive` — using `date` (date part only), `isAM`/`isAm` (AM/PM half-day), and `leaveAccount.name` as the slot label (default `"Congé"`). Leaves whose account name is `télétravail` are **skipped** (remote work is not an absence). Output: one `PlanningSlot(date, period∈{AM,PM}, type)` per half-day, keyed so later sources don't overwrite it.

## PlanningPME (`pme_client.py`)

Used by the same two `HRService` flows for appointments/assignments. Three sequential calls per fetch, sharing one session:

| Step | Call | Auth | Notes |
|---|---|---|---|
| 1. Token | `POST /token`, form body `grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer&assertion=<PME_SERVICE_KEY>` | `X-APPKEY: <PME_API_KEY>` | OAuth2 JWT-bearer grant; returns `access_token` |
| 2. Resource lookup | `GET /api/resource?search=<email>&lookup=email&pageSize=1&jsonWritingType=Normal` | `X-APPKEY` + `Bearer` | Takes `items[0].key` as the resource ID; **no match ⇒ returns `{"items": []}` without calling step 3** (logged warning) |
| 3. Events | `POST /api/do/list?jsonWritingType=Data&withFields=true`, JSON body `{dateFrom: "<start>T00:00:00", dateTo: "<end>T23:59:59", resources: [<id>]}` | `X-APPKEY` + `Bearer` | Returns the appointment list |

Response fields consumed (`PmeScheduleParser`): per `items[]` appointment —

- `status` — accepted only when validated: dict form matches `label` containing *validé/validated*; string form *validée/confirmed/validé*.
- `label` — routes the appointment: matches against `ALLOWED_PROJECTS` (`ho/daytime`, `weekday hno/ooh`, `weekend hno/ooh`, `weekend ho/daytime` — becomes a project slot), `ALLOWED_UNAVAILABILITIES` (`interprojet/idle time`, `récupération/recovery`, `récupération hno / night recovery`, `admin`, `formation / training`), or the literal `note` (label taken from `remark`). Anything else is ignored.
- `start` / `end` — ISO datetimes; date + AM/PM/HNO/DAY period derivation (via `TimeRules`; `hno` in the label forces HNO — unless the label also contains `récupération`, so *récupération hno / night recovery* is treated as a normal unavailability, not an HNO slot).
- `allDay`, `duration.unit/day`, `duration.time.hour` — full-day detection (≥ 7 h counts as a day).
- `project.label`, `project.fields.PROJET`, `fields.RESPDEPL`, `remark` — display label composition (`"<label> - <code>"` + optional responsible on a second line; `PayloadParser` later re-extracts the `P\d{5}(-XX)?` project code from that string).

Conflict rule: Lucca slots are written into the registry first and PME never overwrites an occupied `(date, period)` — leaves win over appointments (a `DAY` slot also blocks `AM`/`PM` and vice versa).

The Excel export additionally runs `PmeScheduleParser.extract_unavailabilities` over the same PME response: validated appointments whose label matches `ALLOWED_UNAVAILABILITIES` become `UnavailabilitySlot(label, start_time, end_time, payload{remark})` rows consumed by `TimesheetExcelExporter` — no extra API call, same fields.

## Azure Communication Services email (`acs_email_client.py`)

Implements the `EmailSender` port; used only by the notification consumer ([messaging reference](servicebus-consumers.md#queue-notification_queue)).

- Endpoint `ACS_ENDPOINT`, sender `SENDER_EMAIL` (`DoNotReply@<managed domain>`), auth via the shared `DefaultAzureCredential` (managed identity + the [custom email-sender role](../infrastructure/identity-and-rbac.md#acs-email)).
- `send()` uses the SDK long-running operation (`begin_send` → `poller.result()`) with a single `to` recipient and both `plainText` and `html` bodies; any terminal status other than `Succeeded` raises `RuntimeError` — which the consumer treats as a transient failure (message abandoned, redelivered).
- The client is closed on app cleanup (`close()`).

## Failure-mode summary

| Failure | Effect |
|---|---|
| Lucca or PME non-2xx / network error | Exception propagates: `GET /api/v1/hr/planning` and `/timesheet/export` return 500. The two fetches run under `asyncio.gather` — one failing fails the whole request |
| PME resource not found for email | Empty event list, planning proceeds with Lucca data only |
| ACS send failure | `RuntimeError` → notification message abandoned → Service Bus redelivery ([at-least-once](servicebus-consumers.md#delivery-guarantees-in-practice)) |
| Missing API keys (empty defaults) | Requests are sent with empty credentials and fail at the vendor — there is no startup validation of `Config` values |
