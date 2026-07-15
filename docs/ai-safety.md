# AI Safety — GridPilot AI

The AI operations agent exists to reduce manual toil, not to become a new source of
risk in critical infrastructure. This document describes how its autonomy is
constrained.

## Principle

> I deliberately constrained the AI agent because reliability and safety matter
> more than agent autonomy in critical infrastructure.

The agent is a diagnostic and recommendation system first, and an actor second.
Every action it can take is pre-classified into a risk tier before the agent ever
runs; the agent cannot invent new actions or escalate its own permissions.

## Risk tiers

### Level 1 — Automatic (agent may execute without approval)

```text
✓ Retry failed API request
✓ Refresh authentication token
✓ Reconnect WebSocket/SSE
✓ Re-run telemetry synchronization
```

These are reversible, side-effect-free-on-failure, and do not change device
behavior — they only affect the platform's connection to a device.

### Level 2 — Approval required

```text
⚠ Restart device connector
⚠ Temporarily disable optimization
⚠ Change charging schedule
```

These change how a device is being operated or how the platform is monitoring it.
The agent proposes the action with its diagnosis and confidence score; execution is
blocked until a human clicks **Approve** in the AI Operations Center.

### Level 3 — Prohibited for AI (no tool exists for these; not reachable at all)

```text
✗ Override battery safety settings
✗ Exceed manufacturer limits
✗ Disable critical protections
```

These are not exposed as callable tools anywhere in the agent's toolset. This is
enforced structurally, not just by prompt instruction — there is no code path from
the agent to these actions.

## Workflow

```text
New anomaly
    → Gather device data (read-only tools)
    → Classify problem
    → Read runbook
    → Diagnose root cause (with confidence score)
    → Risk gate:
        Level 1 → Execute → Verify fix → Resolve
        Level 2 → Human review → [Approve] → Execute → Verify fix → Resolve
    → (Level 3 actions are never reachable)
```

## Tools available to the agent

```python
get_device_status()          # read-only
get_recent_telemetry()       # read-only
check_provider_api()         # read-only
get_customer_configuration() # read-only
search_runbook()             # read-only
refresh_authentication()     # Level 1
restart_connector()          # Level 2
create_incident()            # bookkeeping
notify_engineer()            # bookkeeping
```

The read-only tools are unrestricted — the agent can gather as much context as it
needs, since observation carries no operational risk. Only the two tools that
change platform/device behavior are risk-gated.

## Audit trail

Every tool call, diagnosis, decision, and human approval is written to the
`AgentAction` table: `tool_name`, `input`, `output`, `approved_by`, `risk_level`,
`created_at`. `AgentAction` rows are immutable once written. This means any incident
resolution can be reconstructed after the fact — what the agent observed, what it
concluded, who approved what, and what actually happened when it executed.

## Failure mode: the LLM itself is unavailable

If the LLM API is down or errors out, the agent's diagnosis step fails closed:
the incident is still created and classified by rule-based logic (e.g. "no
telemetry for 17 minutes, last provider response: HTTP 401"), and the dashboard
shows `AI diagnosis: temporarily unavailable` rather than blocking the incident
pipeline or crashing. Telemetry, validation, storage, and rule-based alerting have
no dependency on the LLM at all. See [reliability.md](reliability.md), Scenario D.

## Confidence and escalation

Every AI diagnosis carries a confidence score. Low-confidence diagnoses (below a
configured threshold) are routed to human review regardless of the action's risk
tier — a Level 1 action is only auto-executed when the agent is both low-risk *and*
confident. This avoids a plausible-sounding but wrong diagnosis triggering an
automatic action.
