# Reliability — GridPilot AI

We run critical energy infrastructure, so things have to work. This document
describes the failure scenarios GridPilot AI is built to handle, on purpose, and
how each is verified.

## Scenario A — Device goes offline

**Setup:** a device's expected telemetry interval is 60 seconds. No telemetry
arrives for longer than the configured grace period (default: 3x the interval).

**System behavior:**
1. A background health-check loop compares `now - Device.last_seen_at` against the
   expected interval for every device.
2. When it exceeds the grace period, the device transitions `healthy → degraded`,
   and if it continues to exceed a longer threshold, `degraded → offline`.
3. An `Incident` is created (severity scaled to how long the device has been silent).
4. The AI operations agent picks up the incident, gathers recent telemetry and
   provider API status, and proposes a diagnosis (see [ai-safety.md](ai-safety.md)).

**Verified by:** `tests/integration/test_offline_detection.py` — stop a simulated
device, advance the health-check clock, assert status transitions and an incident
is created.

## Scenario B — Corrupt / physically impossible data

**Setup:** a device reports an out-of-range value, e.g. `{"soc": 147}`.

**System behavior:**
1. The validation stage in the telemetry pipeline checks each metric against a
   physical bound (SoC ∈ [0, 100], power within the device's rated max, temperature
   within a plausible range).
2. Values outside bounds are **rejected**, not clamped or silently accepted — a
   clamped 147% would misrepresent the device's real state.
3. The device is flagged `DATA_QUALITY_WARNING` and the rejected event is logged
   with its raw payload for diagnosis, but no bad value ever reaches the time-series
   store or the optimizer.
4. Repeated rejections from the same device raise an incident, since sustained bad
   data usually indicates a firmware or provider-side bug rather than one bad sample.

**Verified by:** `tests/unit/test_validation.py` — feed known-bad payloads, assert
rejection and status flag; assert good data on the same device afterward still
processes normally.

## Scenario C — Duplicate / replayed commands

**Setup:** the same command is sent twice (network retry, double-click, replay).

**System behavior:**
1. Every command carries an idempotency key (client-supplied or derived from
   `device_id + command_type + intended_effect + time bucket`).
2. On receipt, the API checks Redis/Postgres for an existing command with that key.
3. First occurrence: executes normally, key stored with the result.
4. Second occurrence: **not re-executed** — the stored result is returned and the
   command is recorded as `duplicate_ignored`.

**Verified by:** `tests/integration/test_command_idempotency.py` — send the same
command twice concurrently, assert the device only receives one execution.

## Scenario D — AI agent / LLM unavailable

**Setup:** the LLM API is down, rate-limited, or times out.

**System behavior:**
1. Telemetry ingestion, validation, storage, health monitoring, and rule-based
   alerting **do not depend on the LLM** and keep running unaffected.
2. The AI agent's diagnosis step is wrapped so an LLM failure produces
   `ai_diagnosis: "temporarily unavailable"` on the incident instead of raising or
   blocking the incident pipeline.
3. The incident still gets a rule-based classification (e.g. "device offline,
   last known error: HTTP 401") so an operator has something actionable even
   without an AI diagnosis.
4. Once the LLM is reachable again, the next poll picks up open incidents and
   completes the diagnosis normally.

**Verified by:** `tests/integration/test_ai_degradation.py` — mock the LLM client
to raise, assert the incident pipeline still completes and the dashboard shows
"AI diagnosis: temporarily unavailable" rather than an error page.

## Additional handling demonstrated throughout the telemetry pipeline

- **Duplicate events:** re-delivery of the same `(device_id, timestamp, metric)`
  is a no-op (upsert on the natural key), so at-least-once delivery from simulators
  or real providers never double-counts energy.
- **Out-of-order timestamps:** telemetry is timestamped by the device, not by
  arrival time, and stored keyed on device timestamp — a late-arriving sample from
  30 seconds ago is stored in its correct place, not appended as "now."
- **Retries with backoff:** provider API calls (in adapters) retry transient
  failures (timeouts, 5xx) with exponential backoff and a capped attempt count,
  distinguishing transient failures from ones that should raise an incident
  (e.g. persistent 401).
- **Graceful degradation over hard failure:** every layer is built so that a
  failure in a "smarter" layer (optimization, AI) degrades the experience rather
  than taking down the "dumber," more critical layer (telemetry, alerting).
