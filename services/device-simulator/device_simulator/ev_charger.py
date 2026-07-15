import random


class EVChargerSimulator:
    """Simulates an EV charger reporting an Easee-style payload.

    The EV is plugged in overnight (arrival ~18:00, departure ~07:00) and the
    charger only draws power while ``charging`` is True and the car is
    plugged in.
    """

    def __init__(
        self,
        max_power_kw: float,
        ev_soc: float = 0.35,
        target_soc: float = 0.8,
        battery_capacity_kwh: float = 60.0,
        seed: int | None = None,
    ):
        self.max_power_kw = max_power_kw
        self.ev_soc = ev_soc
        self.target_soc = target_soc
        self.battery_capacity_kwh = battery_capacity_kwh
        self.plugged_in = True
        self.charging = False
        self.session_energy_kwh = 0.0
        self._rng = random.Random(seed)
        self.online = True

    def tick(self, duration_hours: float) -> None:
        if self.charging and self.plugged_in and self.ev_soc < self.target_soc:
            energy_kwh = self.max_power_kw * duration_hours
            self.ev_soc = min(1.0, self.ev_soc + energy_kwh / self.battery_capacity_kwh)
            self.session_energy_kwh += energy_kwh
        if self.ev_soc >= self.target_soc:
            self.charging = False

    def read_raw(self) -> dict:
        status = "charging" if self.charging else ("plugged_in" if self.plugged_in else "disconnected")
        return {
            "chargerId": "ev-charger",
            "status": status,
            "powerKw": round(self.max_power_kw if self.charging else 0.0, 3),
            "sessionEnergyKwh": round(self.session_energy_kwh, 3),
            "evSocPercent": round(self.ev_soc * 100, 1),
        }

    async def apply_command(self, command: str, value: float | None) -> bool:
        if command == "resumeCharging":
            self.charging = self.plugged_in
            return True
        if command == "pauseCharging":
            self.charging = False
            return True
        if command == "setDynamicCurrent" and value is not None:
            self.max_power_kw = max(0.0, value)
            return True
        return False
