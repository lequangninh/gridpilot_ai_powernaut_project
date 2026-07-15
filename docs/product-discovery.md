# Product Discovery — GridPilot AI

## Customer

**SolarFlex Energy GmbH** manages 500 residential energy systems, each containing a
combination of solar panels, a home battery, a heat pump, and an EV charger. Systems
come from different hardware manufacturers (SolarEdge, Tesla, Easee, and others), each
with its own API and data format.

## Personas

**Fleet operator (primary user of the dashboard)**
Monitors hundreds of sites day to day. Needs to know, at a glance, which sites are
healthy and which need attention — not read raw device logs.

**Energy analyst / commercial stakeholder**
Cares about aggregate savings, peak reduction, and self-consumption — the numbers that
justify the platform's cost to SolarFlex's own customers and management.

**On-call engineer**
Gets paged when something needs a human decision. Wants a diagnosis and a proposed
fix already prepared, not a raw alert with no context.

## Discovery findings

Through simulated discovery interviews with a residential energy fleet operator, I
identified three recurring problems:

1. **Operators discover device outages too late.** Devices silently stop reporting;
   nobody notices until a customer complains or a report looks wrong.
2. **Adding new hardware integrations requires repeated manual engineering.** Every
   new manufacturer means another one-off integration project, because there is no
   shared adapter layer.
3. **Flexible assets are not systematically scheduled against electricity prices and
   customer constraints.** Batteries and EVs charge whenever, not when it's cheapest
   or best for the grid.

## Prioritization (impact × effort)

| Problem | Customer impact | Effort | Decision |
|---|---:|---:|---|
| Device outages detected late | 9/10 | 4/10 | Build now |
| Manual manufacturer integration | 9/10 | 7/10 | Build adapter architecture |
| Basic cost optimization | 8/10 | 6/10 | Build now |
| Customer onboarding automation | 8/10 | 6/10 | Build after core platform |
| AI-generated integration assistant | 6/10 | 6/10 | Stretch goal |
| Full energy trading system | 10/10 | 10/10 | **Out of MVP scope** |
| Mobile application | 4/10 | 8/10 | **Do not build** |

The line **"full energy trading system: out of scope"** is deliberate. Wholesale
market participation, real-time bidding, and portfolio balancing are a different
product with different risk and regulatory requirements. Building a convincing
demonstration of device orchestration and reliability is more valuable, for this
project's purpose, than a shallow attempt at trading.

## MVP scope

- One fictional customer, ~10 sites, ~40-50 simulated devices (solar, battery, EV
  charger, heat pump, meter).
- Unified device adapter architecture so a new manufacturer is a new adapter class,
  not a new system.
- Real-time telemetry with explicit handling of duplicate events, out-of-order data,
  missing telemetry, and idempotent commands.
- Battery/EV scheduling against an hourly electricity price curve, with a measurable
  €-savings and peak-reduction number.
- An AI operations agent that investigates incidents, proposes fixes, and only acts
  automatically on low-risk actions — everything else needs a human click.
- A dashboard that answers "is my fleet healthy" and "how much did this save me"
  in the first five seconds.

## What GridPilot AI deliberately does not do (yet)

- Trade energy on wholesale markets.
- Control real hardware (all devices are simulated; the adapter interface is what
  would change to support real hardware, not the rest of the system).
- Ship a mobile app — the dashboard is responsive web, which covers the "check it on
  my phone" need without the cost of a separate native app.
- Let the AI agent execute anything above Level 1 risk without a human approving it.

## Why this project, and why now

Operators currently check device dashboards manually. Some devices stop reporting
without anyone noticing. Batteries charge at expensive times, EVs create demand
peaks, and onboarding every new hardware manufacturer requires custom engineering.
The customer's ask is simple to state and hard to build well:

> "Can you give us one platform that connects all devices, automatically optimizes
> their operation, and alerts us only when human intervention is actually
> necessary?"

GridPilot AI is the answer: a unified integration layer, a real-time reliability
layer, an optimization engine with a measurable commercial outcome, and a
constrained AI operations agent that reduces manual toil without becoming a new
source of risk.
