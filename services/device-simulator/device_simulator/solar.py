import math
import random


class SolarSimulator:
    """Simulates a rooftop solar inverter reporting a SolarEdge-style payload.

    Production follows a daily bell curve (peak at solar noon) modulated by a
    slowly-varying weather factor, plus small sensor noise.
    """

    def __init__(self, peak_power_kw: float, seed: int | None = None):
        self.peak_power_kw = peak_power_kw
        self._rng = random.Random(seed)
        self._weather_factor = self._rng.uniform(0.6, 1.0)
        self.online = True

    def tick(self, hour_of_day: float) -> None:
        # Weather drifts slowly rather than jumping every tick.
        self._weather_factor = min(
            1.0, max(0.15, self._weather_factor + self._rng.uniform(-0.03, 0.03))
        )

    def current_output_kw(self, hour_of_day: float) -> float:
        # Bell curve centered at 13:00, zero before 06:00 and after 20:00.
        daylight = max(0.0, math.sin(math.pi * (hour_of_day - 6.0) / 14.0))
        noise = self._rng.uniform(0.97, 1.03)
        return round(self.peak_power_kw * daylight * self._weather_factor * noise, 3)

    def read_raw(self, hour_of_day: float) -> dict:
        power_w = self.current_output_kw(hour_of_day) * 1000.0
        return {"solar_power": round(power_w, 1), "unit": "W"}

    async def apply_command(self, command: str, value: float | None) -> bool:
        return False  # generation-only device, no controllable commands
