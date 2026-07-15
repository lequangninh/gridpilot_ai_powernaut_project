# GridPilot AI

> A real-time platform that connects solar panels, batteries, EV chargers, and heat
> pumps, predicts electricity prices, automatically schedules flexible devices to
> reduce costs and grid stress, and uses a risk-gated AI operations agent to detect
> and resolve device and data problems — without ever controlling real hardware
> unsupervised.

Built for **SolarFlex Energy GmbH**, a fictional operator of 500 residential energy
systems. See [docs/product-discovery.md](docs/product-discovery.md) for the full
customer story and [docs/architecture.md](docs/architecture.md) for the system design.

## Quickstart

```bash
cp .env.example .env
# optional: set ANTHROPIC_API_KEY in .env for AI-phrased diagnoses.
# The platform runs fully without it — see docs/reliability.md Scenario D.

docker compose up --build
```

- Dashboard: http://localhost:3000
- API: http://localhost:8000 (docs at `/docs`)
- On first boot, a fictional fleet (10 sites, 50 simulated devices) is seeded and
  telemetry starts flowing immediately.

## What to look at first

1. **Fleet overview** (`/`) — live device health and power across the fleet.
2. **A site page** (`/sites/{id}`) — energy flow diagram, then click **Run
   Optimization** to see today's projected savings and peak reduction.
3. **AI Operations Center** (`/incidents`) — click **Simulate Offline** on any
   device from its site page, wait a few seconds, and watch the AI agent diagnose
   and (for low-risk causes) automatically resolve the incident, with a full audit
   trail. Level-2 actions wait here for your approval.

## Architecture

```text
Devices (simulated) → Device Adapters → FastAPI → Postgres / Redis
                                            │
                          ┌─────────────────┼──────────────────┐
                          ▼                 ▼                  ▼
                  Optimization Engine   AI Ops Agent      Next.js Dashboard
                    (SciPy LP)           (LangGraph)         (SSE live)
```

Full write-up: [docs/architecture.md](docs/architecture.md). Key decisions are
recorded as ADRs in [docs/adr/](docs/adr/).

## Repository layout

```text
apps/
  web/                  Next.js dashboard
  api/                  FastAPI application (routers, DB models, Alembic)
services/
  telemetry/            Validation & normalization pipeline
  optimization/          Battery/EV scheduling (linear programming)
  device-simulator/      The energy digital twin
  ai-operations-agent/   LangGraph incident-investigation agent
packages/
  shared-schemas/        Cross-service Pydantic contracts
  device-adapters/       Unified device integration layer
docs/                    Product discovery, architecture, reliability, AI safety, ADRs
tests/
  unit/                  Adapters, validation, optimizer, classifier, simulators
  integration/           Offline detection, command idempotency, AI degradation
```

## Why this architecture

- **One adapter interface, any manufacturer.** [ADR 001](docs/adr/001-device-adapter-pattern.md)
  — adding hardware means writing one adapter class, not touching the rest of the
  system.
- **Reliability is a feature, not an afterthought.** [docs/reliability.md](docs/reliability.md)
  walks through four failure scenarios the system is built to handle on purpose:
  device dropout, corrupt telemetry, duplicate commands, and AI/LLM unavailability.
- **The AI agent cannot freely control devices.** [docs/ai-safety.md](docs/ai-safety.md)
  — every action is pre-classified into a risk tier; Level 3 actions (safety
  overrides, exceeding manufacturer limits) have no code path from the agent at all.
- **Modular monolith, not microservices**, at this scale — see
  [docs/architecture.md](docs/architecture.md#why-a-modular-monolith-not-microservices).

## Running tests

```bash
# Postgres + Redis must be reachable (docker compose up -d postgres redis is enough)
python -m venv .venv && source .venv/Scripts/activate   # or .venv/bin/activate on macOS/Linux
pip install -r apps/api/requirements.txt -r tests/requirements.txt
pip install --no-deps -e packages/shared-schemas -e packages/device-adapters \
  -e services/device-simulator -e services/telemetry -e services/optimization \
  -e services/ai-operations-agent

pytest tests/unit tests/integration
```

Unit tests need no external services. Integration tests need a Postgres reachable
at `TEST_DATABASE_URL` (defaults to `localhost:5433/gridpilot_test`, matching the
compose file's non-standard host port — see the note below).

## Local development without Docker

```bash
# Backend
docker compose up -d postgres redis
cd apps/api
alembic upgrade head
uvicorn app.main:app --reload

# Frontend
cd apps/web
npm install
npm run dev
```

**Note on the Postgres port:** `docker-compose.yml` maps the database to host port
**5433**, not 5432, to avoid clashing with a locally installed PostgreSQL service.
The `api` container itself always talks to `postgres:5432` over the internal Docker
network — this only matters when connecting from the host (e.g. a local `psql` or
running the API outside Docker).

## Tech stack

Next.js/TypeScript/Tailwind/Recharts · FastAPI/SQLAlchemy/Pydantic · PostgreSQL ·
Redis · LangGraph · SciPy (linear programming) · Docker Compose.
See [docs/architecture.md](docs/architecture.md) for the full stack and the
reasoning behind each choice.

## Demo script

See [PLAN.md](PLAN.md#10-demo-script-target-3–5-min) for the full walkthrough:
fleet overview → site optimization savings → kill a device → AI diagnosis →
approve fix → incident resolved.
