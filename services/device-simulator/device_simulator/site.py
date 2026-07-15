import math
import random

from device_simulator.battery import BatterySimulator
from device_simulator.device_handle import DeviceHandle
from device_simulator.ev_charger import EVChargerSimulator
from device_simulator.heat_pump import HeatPumpSimulator
from device_simulator.meter import MeterSimulator
from device_simulator.solar import SolarSimulator


class SiteSimulator:
    """Composes one customer site's devices and keeps their physical state
    consistent — e.g. the meter's net reading is derived from every other
    device's current power draw/generation, not simulated independently.
    """

    def __init__(self, site_id: str, seed: int | None = None):
        self.site_id = site_id
        rng = random.Random(seed)
        self._base_load_kw = rng.uniform(0.6, 1.8)
        self._rng = rng

        self.devices: dict[str, DeviceHandle] = {}

        solar = SolarSimulator(peak_power_kw=rng.uniform(4.0, 9.0), seed=seed)
        battery = BatterySimulator(
            capacity_kwh=rng.uniform(7.5, 13.5),
            soc=rng.uniform(0.2, 0.6),
            max_power_kw=rng.uniform(3.0, 5.0),
            seed=seed,
        )
        ev = EVChargerSimulator(max_power_kw=rng.choice([7.4, 11.0, 22.0]), seed=seed)
        heat_pump = HeatPumpSimulator(rated_power_kw=rng.uniform(1.5, 3.5), seed=seed)
        meter = MeterSimulator(seed=seed)

        for suffix, device_type, sim in [
            ("solar", "solar", solar),
            ("battery", "battery", battery),
            ("ev", "ev_charger", ev),
            ("heatpump", "heat_pump", heat_pump),
            ("meter", "meter", meter),
        ]:
            device_id = f"{site_id}-{suffix}"
            self.devices[device_id] = DeviceHandle(
                device_id=device_id, device_type=device_type, simulator=sim
            )

    @property
    def base_load_kw(self) -> float:
        return self._base_load_kw

    def _base_load(self, hour_of_day: float) -> float:
        # Morning + evening household load bumps.
        morning = math.exp(-((hour_of_day - 7.5) ** 2) / 2.0)
        evening = math.exp(-((hour_of_day - 19.5) ** 2) / 3.0)
        return self._base_load_kw * (1.0 + 0.8 * morning + 1.3 * evening)

    def tick(self, hour_of_day: float, duration_hours: float) -> None:
        solar = self.devices[f"{self.site_id}-solar"].simulator
        battery = self.devices[f"{self.site_id}-battery"].simulator
        ev = self.devices[f"{self.site_id}-ev"].simulator
        heat_pump = self.devices[f"{self.site_id}-heatpump"].simulator
        meter = self.devices[f"{self.site_id}-meter"].simulator

        solar.tick(hour_of_day)
        battery.tick(duration_hours)
        ev.tick(duration_hours)
        heat_pump.tick(hour_of_day)

        solar_kw = solar.current_output_kw(hour_of_day)
        load_kw = self._base_load(hour_of_day) + heat_pump.read_raw()["power_draw_kw"]
        ev_kw = ev.max_power_kw if ev.charging else 0.0

        net_grid_kw = load_kw + ev_kw + battery.current_power_kw - solar_kw
        meter.set_reading(net_grid_kw)

    def get_device(self, device_id: str) -> DeviceHandle:
        return self.devices[device_id]
