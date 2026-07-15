from datetime import UTC, datetime

from shared_schemas import DeviceTelemetry, DeviceType

from device_adapters.base import DeviceCommandError, EnergyDeviceAdapter

_COMMAND_MAP = {
    "start_charging": "START_CHARGING",
    "stop_charging": "STOP_CHARGING",
    "start_discharging": "START_DISCHARGING",
    "stop_discharging": "STOP_DISCHARGING",
    "set_power_target": "SET_TARGET_POWER",
}


class BatteryAdapter(EnergyDeviceAdapter):
    """Normalizes a Tesla-Powerwall-style payload:

    {"device_type": "battery", "soc": 67, "charging_power_kw": 2.4, "temperature_c": 29.1}
    """

    async def get_telemetry(self) -> DeviceTelemetry:
        raw = await self._fetch_raw()
        soc = float(raw["soc"])
        power_kw = float(raw["charging_power_kw"])
        return DeviceTelemetry(
            device_id=self.device_id,
            device_type=DeviceType.BATTERY,
            timestamp=datetime.now(UTC),
            power_kw=power_kw,
            status="ok",
            metrics={
                "soc_percent": soc,
                "power_kw": power_kw,
                "temperature_c": float(raw.get("temperature_c", 0.0)),
            },
            raw=raw,
        )

    async def execute_command(self, command: str, value: float | None = None) -> bool:
        vendor_command = _COMMAND_MAP.get(command)
        if vendor_command is None:
            raise DeviceCommandError(f"BatteryAdapter cannot execute command '{command}'")
        return await self._execute_raw(vendor_command, value)
