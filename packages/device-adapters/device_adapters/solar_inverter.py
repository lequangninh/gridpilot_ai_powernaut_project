from datetime import UTC, datetime

from shared_schemas import DeviceTelemetry, DeviceType

from device_adapters.base import DeviceCommandError, EnergyDeviceAdapter


class SolarInverterAdapter(EnergyDeviceAdapter):
    """Normalizes a SolarEdge-style payload:

    {"solar_power": 4500, "unit": "W"}
    """

    async def get_telemetry(self) -> DeviceTelemetry:
        raw = await self._fetch_raw()
        power_w = float(raw["solar_power"])
        unit = raw.get("unit", "W")
        power_kw = power_w / 1000.0 if unit == "W" else power_w
        return DeviceTelemetry(
            device_id=self.device_id,
            device_type=DeviceType.SOLAR,
            timestamp=datetime.now(UTC),
            power_kw=power_kw,
            status="ok",
            metrics={"power_kw": power_kw},
            raw=raw,
        )

    async def execute_command(self, command: str, value: float | None = None) -> bool:
        # Solar inverters in this system are generation-only: no controllable
        # commands are exposed. Curtailment could be added here in the future.
        raise DeviceCommandError("SolarInverterAdapter does not support commands")
