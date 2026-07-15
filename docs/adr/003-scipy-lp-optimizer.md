# ADR 003 — SciPy Linear Programming for the MVP Optimizer

## Status
Accepted

## Context
The optimization engine must schedule battery charge/discharge (and later EV
charging) against an hourly electricity price curve, subject to state-of-charge
bounds, power limits, and an EV ready-by-departure constraint. Candidate approaches
range from a hand-written greedy heuristic to a full mixed-integer program (OR-Tools
CP-SAT) to a machine-learned policy.

## Decision
Formulate the problem as a linear program and solve it with `scipy.optimize.linprog`:
minimize `Σ P_grid,t · C_t` over the planning horizon, subject to SoC bounds
(`SOC_min ≤ SOC_t ≤ SOC_max`), charge power limits (`P_charge,t ≤ P_charge,max`), and
the EV constraint (`SOC_EV(t_departure) ≥ SOC_required`), all expressed as linear
(in)equalities over per-timestep charge/discharge decision variables.

## Consequences

**Positive:**
- SciPy is already a dependency-light, well-understood library; no new heavyweight
  solver dependency (OR-Tools is a larger install and steeper API) for an MVP-scale
  problem (a handful of devices, a 24-48h horizon).
- LP formulation directly mirrors the constraints in the brief and is easy to explain
  and defend in an interview: the objective and constraints are the actual math, not
  a black box.
- Runs fast enough to compute a plan interactively from the dashboard.

**Negative / trade-offs:**
- A pure LP can't natively express discrete/binary decisions (e.g. "battery is either
  charging or discharging, not both, and there's a fixed cost to switching modes").
  The MVP formulation avoids needing binaries by allowing net charge power to be
  positive or negative in one continuous variable per timestep and clamping via
  bounds rather than mode-switching logic — an acceptable simplification for a
  single battery without a switching cost.
- If a future requirement needs true mixed-integer constraints (e.g. multiple
  batteries with startup costs, or unit-commitment-style logic), this ADR should be
  revisited in favor of OR-Tools CP-SAT.

## Alternatives considered
- **Greedy heuristic** ("charge whenever price is in the cheapest N hours"): simpler
  but doesn't correctly handle overlapping constraints (SoC bounds interacting with
  the EV deadline); rejected as the optimizer is meant to demonstrate real
  optimization, not a lookup table.
- **OR-Tools MILP**: more powerful, but heavier dependency and more complexity than
  the MVP's single-battery-plus-EV problem requires. Kept as the documented upgrade
  path, not built now.
