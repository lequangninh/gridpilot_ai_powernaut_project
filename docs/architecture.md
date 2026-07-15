# Architecture — GridPilot AI

## System overview

```text
┌──────────────────────────────────────┐
│          Energy Devices              │
│  Solar │ Battery │ EV │ Heat Pump    │
│  (simulated, vendor-shaped JSON)     │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│        Device Integration Layer      │
│  packages/device-adapters            │
│  BatteryAdapter, EVChargerAdapter,   │
│  SolarInverterAdapter, ModbusAdapter,│
│  SimulatedDeviceAdapter              │
└───────────────┬──────────────────────┘
                │  normalized DeviceTelemetry
                ▼
┌──────────────────────────────────────┐
│            FastAPI Backend           │
│  apps/api                            │
│  Device API · Telemetry API          │
│  Optimization API · Incident API     │
└───────────────┬──────────────────────┘
                │
        ┌───────┴─────────┐
        ▼                 ▼
┌──────────────┐    ┌──────────────────┐
│ PostgreSQL   │    │ Redis            │
│ (+Timescale) │    │ idempotency, SSE │
└──────────────┘    └──────────────────┘
        │
        ▼
┌──────────────────────────────────────┐
│   Energy Optimization Engine         │
│   services/optimization              │
│   price/solar/load forecast          │
│   battery + EV scheduling (LP)       │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│   AI Energy Operations Agent         │
│   services/ai-operations-agent       │
│   LangGraph: detect → diagnose →     │
│   risk-gate → act/escalate → verify  │
└───────────────┬──────────────────────┘
                │
                ▼
┌──────────────────────────────────────┐
│          Next.js Dashboard           │
│  apps/web                            │
│  Fleet overview · Site flow ·        │
│  Device detail · AI Ops Center       │
└──────────────────────────────────────┘
```

## Component responsibilities

**Device simulators** (`services/device-simulator`) generate realistic telemetry per
device type, deliberately shaped like different vendor APIs (different field names,
units, nesting) so the adapter layer has real normalization work to do.

**Device adapters** (`packages/device-adapters`) implement a single `EnergyDeviceAdapter`
interface (`get_telemetry`, `execute_command`). Adding a new manufacturer means adding
one adapter class — nothing else in the system changes. This is the architectural
answer to hardware fragmentation.

**Telemetry pipeline** (`services/telemetry`) ingests adapter output through
validate → normalize → persist → publish. Validation rejects physically impossible
readings (e.g. SoC > 100%) without crashing the pipeline. Persistence is idempotent
(dedup by device + timestamp + metric). Publish fans out to SSE subscribers for live
dashboard updates.

**FastAPI backend** (`apps/api`) exposes REST endpoints for customers, sites, devices,
telemetry, commands, optimization, and incidents (see API contract below), plus an
SSE stream for live updates. It owns the Postgres schema via SQLAlchemy + Alembic.

**Optimization engine** (`services/optimization`) takes price/solar/load forecasts and
device constraints and produces an hourly charge/discharge schedule that minimizes
grid cost, using a linear program (SciPy `linprog`). It reports baseline vs. optimized
cost so the value is measurable, not just "the algorithm ran."

**AI operations agent** (`services/ai-operations-agent`) is a LangGraph state machine
that investigates incidents using read-only tools first, consults a runbook, proposes
a diagnosis with a confidence score, and either executes (Level 1 risk) or waits for
human approval (Level 2). It never has access to Level 3 actions at all — those aren't
exposed as callable tools. See [ai-safety.md](ai-safety.md).

**Dashboard** (`apps/web`) is a thin read/act layer: it displays what the backend
computed and lets an operator approve or reject proposed AI actions. It does not
contain business logic.

## Data flow (telemetry → dashboard)

```text
Simulator → Adapter.get_telemetry() → validate → normalize
    → INSERT Telemetry (idempotent) → update Device.last_seen_at/status
    → publish event → SSE → Dashboard (live update)
```

## Data flow (incident → resolution)

```text
Health monitor detects stale device → create Incident
    → AI agent: gather device data → classify → read runbook → diagnose
    → risk gate:
        Level 1 → execute automatically → verify → resolve
        Level 2 → notify operator → [Approve] → execute → verify → resolve
    → every step written to AgentAction (audit trail)
```

## API contract

```text
POST   /api/v1/customers
GET    /api/v1/customers/{id}

POST   /api/v1/sites
GET    /api/v1/sites/{id}

GET    /api/v1/devices
GET    /api/v1/devices/{id}
GET    /api/v1/devices/{id}/telemetry
GET    /api/v1/devices/stream            (SSE)

POST   /api/v1/devices/{id}/commands

POST   /api/v1/optimization/run
GET    /api/v1/optimization/{id}

GET    /api/v1/incidents
GET    /api/v1/incidents/{id}
POST   /api/v1/incidents/{id}/investigate
POST   /api/v1/incidents/{id}/approve-action
```

## Data model

See [SQLAlchemy models](../apps/api/app/models) for the source of truth. Summary:

```text
Customer → Site → Device → Telemetry
                        └→ Command
Site → OptimizationPlan
Device → Incident → AgentAction
```

Key invariants:
- `Telemetry` rows are append-only and deduplicated on `(device_id, timestamp, metric)`.
- `Command.idempotency_key` is unique; a repeated key returns the original result
  instead of re-executing.
- `Device.status` is derived from `last_seen_at` vs. the device's expected report
  interval, recomputed by a background health-check loop — not set ad hoc.
- `AgentAction` rows are immutable once written — they are the audit trail, not
  working state.

## Why a modular monolith, not microservices

The repository layout groups code by responsibility (`services/telemetry`,
`services/optimization`, `services/ai-operations-agent`) but these ship as Python
packages imported by a single FastAPI process, not separate deployables. At this
scale, separate services would add operational overhead (service discovery, network
calls, distributed tracing) without a corresponding benefit — there's one team, one
deploy, and no independent scaling requirement yet. The module boundaries are real
(each has its own interface and tests); the deployment topology is simple on purpose.
If a component later needs independent scaling (e.g. telemetry ingestion under heavy
load), it can be extracted because the boundary already exists.
