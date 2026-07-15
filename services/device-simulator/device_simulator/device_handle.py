import random
from dataclasses import dataclass, field
from typing import Any, Literal

from device_simulator.exceptions import ProviderAuthError, ProviderTimeoutError

FailMode = Literal["auth_error", "timeout"] | None


@dataclass
class DeviceHandle:
    """Wraps a single simulator instance with the online/failure state that
    lets a demo operator (or a test) inject the exact failures
    docs/reliability.md describes, without touching the simulator's physics.
    """

    device_id: str
    device_type: str
    simulator: Any
    online: bool = True
    fail_mode: FailMode = None
    expected_interval_seconds: int = 60

    async def fetch_raw(self, **read_kwargs) -> dict:
        if not self.online:
            if self.fail_mode == "timeout":
                raise ProviderTimeoutError(f"{self.device_id}: provider API timed out")
            raise ProviderAuthError(f"{self.device_id}: provider API returned HTTP 401")
        return self.simulator.read_raw(**read_kwargs)

    async def execute_raw(self, command: str, value: float | None) -> bool:
        if not self.online:
            raise ProviderAuthError(f"{self.device_id}: provider API returned HTTP 401")
        return await self.simulator.apply_command(command, value)

    def go_offline(self, fail_mode: FailMode = "auth_error") -> None:
        self.online = False
        self.fail_mode = fail_mode

    def go_online(self) -> None:
        self.online = True
        self.fail_mode = None
