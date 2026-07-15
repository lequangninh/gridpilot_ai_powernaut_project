from datetime import UTC, datetime

from device_simulator.device_handle import DeviceHandle
from device_simulator.site import SiteSimulator


class SimulatorRegistry:
    """Owns every simulated site/device for the process and is the single
    source of truth adapters bind their ``fetch_raw``/``execute_raw``
    callables to. Uses real wall-clock time of day to drive the solar and
    heat-pump curves, so the demo always looks "live" without a separate
    simulated clock.
    """

    def __init__(self):
        self._sites: dict[str, SiteSimulator] = {}
        self._devices: dict[str, DeviceHandle] = {}

    def add_site(self, site_id: str, seed: int | None = None) -> SiteSimulator:
        site = SiteSimulator(site_id, seed=seed)
        self._sites[site_id] = site
        self._devices.update(site.devices)
        return site

    def get_device(self, device_id: str) -> DeviceHandle:
        return self._devices[device_id]

    def all_device_ids(self) -> list[str]:
        return list(self._devices.keys())

    @property
    def sites(self) -> dict[str, SiteSimulator]:
        return self._sites

    @staticmethod
    def hour_of_day() -> float:
        now = datetime.now(UTC)
        return now.hour + now.minute / 60.0 + now.second / 3600.0

    def tick_all(self, duration_hours: float) -> None:
        hour = self.hour_of_day()
        for site in self._sites.values():
            site.tick(hour, duration_hours)

    async def fetch_raw(self, device_id: str) -> dict:
        handle = self._devices[device_id]
        kwargs = {"hour_of_day": self.hour_of_day()} if handle.device_type == "solar" else {}
        return await handle.fetch_raw(**kwargs)

    async def execute_raw(self, device_id: str, command: str, value: float | None) -> bool:
        return await self._devices[device_id].execute_raw(command, value)
