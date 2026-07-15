import random


class BatterySimulator:
    """Simulates a home battery reporting a Tesla-Powerwall-style payload."""

    def __init__(
        self,
        capacity_kwh: float,
        soc: float,
        max_power_kw: float,
        efficiency: float = 0.95,
        seed: int | None = None,
    ):
        self.capacity_kwh = capacity_kwh
        self.soc = soc  # 0.0 - 1.0
        self.max_power_kw = max_power_kw
        self.efficiency = efficiency
        self._rng = random.Random(seed)
        self._mode = "idle"  # idle | charging | discharging
        self._target_power_kw = max_power_kw
        self.temperature_c = 25.0
        self.online = True

    def charge(self, power_kw: float, duration_hours: float) -> None:
        power_kw = min(power_kw, self.max_power_kw)
        energy_kwh = power_kw * duration_hours * self.efficiency
        self.soc = min(1.0, self.soc + energy_kwh / self.capacity_kwh)

    def discharge(self, power_kw: float, duration_hours: float) -> None:
        power_kw = min(power_kw, self.max_power_kw)
        energy_kwh = power_kw * duration_hours / self.efficiency
        self.soc = max(0.0, self.soc - energy_kwh / self.capacity_kwh)

    def tick(self, duration_hours: float) -> None:
        if self._mode == "charging" and self.soc < 1.0:
            self.charge(self._target_power_kw, duration_hours)
        elif self._mode == "discharging" and self.soc > 0.0:
            self.discharge(self._target_power_kw, duration_hours)
        if self.soc >= 1.0 and self._mode == "charging":
            self._mode = "idle"
        if self.soc <= 0.0 and self._mode == "discharging":
            self._mode = "idle"
        self.temperature_c = round(25.0 + self._rng.uniform(-1.5, 4.0), 1)

    @property
    def current_power_kw(self) -> float:
        if self._mode == "charging":
            return self._target_power_kw
        if self._mode == "discharging":
            return -self._target_power_kw
        return 0.0

    def read_raw(self) -> dict:
        return {
            "device_type": "battery",
            "soc": round(self.soc * 100, 1),
            "charging_power_kw": round(self.current_power_kw, 3),
            "temperature_c": self.temperature_c,
        }

    async def apply_command(self, command: str, value: float | None) -> bool:
        if command == "START_CHARGING":
            self._mode = "charging"
            self._target_power_kw = min(value, self.max_power_kw) if value else self.max_power_kw
            return True
        if command == "STOP_CHARGING" and self._mode == "charging":
            self._mode = "idle"
            return True
        if command == "START_DISCHARGING":
            self._mode = "discharging"
            self._target_power_kw = min(value, self.max_power_kw) if value else self.max_power_kw
            return True
        if command == "STOP_DISCHARGING" and self._mode == "discharging":
            self._mode = "idle"
            return True
        if command == "SET_TARGET_POWER" and value is not None:
            self._target_power_kw = min(abs(value), self.max_power_kw)
            return True
        return False
