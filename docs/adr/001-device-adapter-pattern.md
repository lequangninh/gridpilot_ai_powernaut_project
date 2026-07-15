# ADR 001 — Device Adapter Pattern for Hardware Integration

## Status
Accepted

## Context
GridPilot AI must integrate solar inverters, batteries, EV chargers, and heat pumps
from multiple manufacturers (SolarEdge, Tesla, Easee, generic Modbus devices, and
more over time). Each manufacturer exposes a different API shape, unit convention,
and command set. Historically in energy software, every new manufacturer becomes a
one-off engineering project: new endpoints, new parsing logic, new bugs, scattered
throughout the codebase wherever device data is used.

## Decision
Define a single abstract interface, `EnergyDeviceAdapter`, with two methods:
`get_telemetry() -> DeviceTelemetry` and `execute_command(command, value) -> bool`.
Every manufacturer integration is a concrete subclass that translates vendor-specific
data into the normalized `DeviceTelemetry` shape and translates normalized commands
into vendor-specific API calls. No other part of the system — ingestion, storage,
optimization, the AI agent, the dashboard — ever sees a vendor-specific shape.

```python
class EnergyDeviceAdapter(ABC):
    @abstractmethod
    async def get_telemetry(self) -> DeviceTelemetry: ...
    @abstractmethod
    async def execute_command(self, command: str, value: float | None = None) -> bool: ...
```

## Consequences

**Positive:**
- Adding a new manufacturer means writing one adapter class and its tests — nothing
  downstream changes.
- Vendor quirks (field names, units, nesting, auth schemes) are isolated to the
  adapter, not leaked into business logic.
- Adapters are independently testable against recorded vendor fixtures.
- The `SimulatedDeviceAdapter` lets the whole rest of the system be developed and
  demoed without any real hardware, using the exact same interface real adapters use.

**Negative / trade-offs:**
- The common interface must be a genuine least-common-denominator across very
  different device types (a heat pump's "command" vocabulary differs from a
  battery's). We handle this with a small structured `command` string plus an
  optional numeric `value`, rather than per-device-type methods — flexible enough
  for the MVP's actual command set (start/stop charging, set power target).
- Some vendor-specific capabilities that don't fit the common interface are
  deliberately not exposed in v1 (e.g. inverter firmware updates). This is an
  acceptable MVP cut, not an architectural dead end — the interface can grow.

## Alternatives considered
- **Per-vendor microservice**: rejected — far more operational overhead for no
  benefit at this scale; see the architecture doc's modular-monolith rationale.
- **Generic key-value passthrough (no normalization)**: rejected — pushes vendor
  knowledge into every consumer of device data, which is the exact problem being
  solved.
