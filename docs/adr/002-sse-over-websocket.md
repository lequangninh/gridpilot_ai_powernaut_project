# ADR 002 — Server-Sent Events over WebSocket for Live Dashboard Updates

## Status
Accepted

## Context
The dashboard needs live updates for device telemetry, fleet health, and incident
status. Data flows one direction: backend → dashboard. The dashboard does not need
to push arbitrary messages back over the same channel — user actions (approving an
AI action, running optimization) are regular request/response API calls.

## Decision
Use Server-Sent Events (SSE) over HTTP for the live stream (`GET /api/v1/devices/stream`),
not a WebSocket connection.

## Consequences

**Positive:**
- SSE is plain HTTP: works through standard proxies/load balancers without upgrade
  handling, reconnects automatically in the browser (`EventSource`), and needs no
  extra library on the frontend.
- Simpler backend: FastAPI can stream an `EventSourceResponse` from an async
  generator backed by a Redis pub/sub channel, with no separate connection
  lifecycle/heartbeat management to hand-roll.
- Matches the actual data flow: one-directional, server-push, text/JSON events.

**Negative / trade-offs:**
- SSE is one-directional — if a future feature needs low-latency client→server
  messages over the same channel (e.g. collaborative editing), this would need to
  change. Nothing in the current or near-term roadmap needs that.
- Browser connection limits per origin are lower for HTTP/1.1 SSE than a single
  WebSocket, though this isn't a practical concern for one dashboard tab.

## Alternatives considered
- **WebSocket**: more capable (bidirectional) but more operational and client
  complexity than this product currently needs. Revisit if bidirectional real-time
  interaction becomes a real requirement.
- **Polling**: simplest possible, but the brief explicitly calls out "live" status
  as a differentiator; polling would undercut both the real-time story and the
  demo's visual impact.
