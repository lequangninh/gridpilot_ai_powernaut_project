import math
import random


class HeatPumpSimulator:
    """Simulates a heat pump reporting a generic vendor payload.

    Power draw is a simple function of the gap between outdoor and target
    room temperature — colder outside means more power to hold the target.
    """

    def __init__(self, rated_power_kw: float, target_room_temp_c: float = 21.0, seed: int | None = None):
        self.rated_power_kw = rated_power_kw
        self.target_room_temp_c = target_room_temp_c
        self._rng = random.Random(seed)
        self.online = True

    def _outdoor_temp_c(self, hour_of_day: float) -> float:
        # Coldest ~04:00, mildest ~15:00.
        return 4.0 + 6.0 * math.sin(math.pi * (hour_of_day - 4.0) / 12.0)

    def tick(self, hour_of_day: float) -> None:
        self._last_outdoor_temp_c = self._outdoor_temp_c(hour_of_day)

    def read_raw(self) -> dict:
        outdoor = getattr(self, "_last_outdoor_temp_c", self._outdoor_temp_c(12.0))
        gap = max(0.0, self.target_room_temp_c - outdoor)
        load_fraction = min(1.0, gap / 25.0)
        power_kw = round(self.rated_power_kw * load_fraction * self._rng.uniform(0.9, 1.05), 3)
        flow_temp_c = round(30.0 + load_fraction * 25.0, 1)
        return {
            "device_type": "heat_pump",
            "power_draw_kw": power_kw,
            "flow_temp_c": flow_temp_c,
            "target_room_temp_c": self.target_room_temp_c,
        }

    async def apply_command(self, command: str, value: float | None) -> bool:
        if command == "set_target_power_kw" and value is not None:
            self.rated_power_kw = max(0.0, value)
            return True
        return False
