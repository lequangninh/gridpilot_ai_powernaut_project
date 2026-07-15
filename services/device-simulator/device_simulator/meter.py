import random


class MeterSimulator:
    """Simulates a smart electricity meter.

    Unlike the other devices, the meter doesn't have independent physical
    state — its reading is derived each tick from the net power flow of every
    other device at the site (solar - load - battery ± EV). ``SiteSimulator``
    computes that net figure and calls ``set_reading`` on this object.
    """

    def __init__(self, seed: int | None = None):
        self._rng = random.Random(seed)
        self.import_power_kw = 0.0
        self.export_power_kw = 0.0
        self.online = True

    def set_reading(self, net_grid_power_kw: float) -> None:
        if net_grid_power_kw >= 0:
            self.import_power_kw = round(net_grid_power_kw, 3)
            self.export_power_kw = 0.0
        else:
            self.import_power_kw = 0.0
            self.export_power_kw = round(-net_grid_power_kw, 3)

    def read_raw(self) -> dict:
        return {
            "import_power_kw": self.import_power_kw,
            "export_power_kw": self.export_power_kw,
            "voltage_v": round(230.0 + self._rng.uniform(-1.5, 1.5), 1),
        }

    async def apply_command(self, command: str, value: float | None) -> bool:
        return False  # read-only device
