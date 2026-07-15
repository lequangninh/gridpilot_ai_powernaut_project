from abc import ABC, abstractmethod
from typing import Awaitable, Callable

from shared_schemas import DeviceTelemetry

# In production these callables perform an HTTP call to the vendor's cloud API.
# In the simulated environment they read from / write to an in-process device
# simulator. Either way, adapters never know or care which one they're bound to.
FetchRaw = Callable[[], Awaitable[dict]]
ExecuteRaw = Callable[[str, float | None], Awaitable[bool]]


class DeviceCommandError(RuntimeError):
    """Raised when a command cannot be translated or executed for this device."""


class EnergyDeviceAdapter(ABC):
    """Normalized interface every hardware integration must implement.

    Adding a new manufacturer means writing one subclass of this interface —
    nothing else in the system (ingestion, storage, optimization, the AI agent,
    the dashboard) needs to change. See docs/adr/001-device-adapter-pattern.md.
    """

    def __init__(self, device_id: str, fetch_raw: FetchRaw, execute_raw: ExecuteRaw):
        self.device_id = device_id
        self._fetch_raw = fetch_raw
        self._execute_raw = execute_raw

    @abstractmethod
    async def get_telemetry(self) -> DeviceTelemetry: ...

    @abstractmethod
    async def execute_command(self, command: str, value: float | None = None) -> bool: ...
