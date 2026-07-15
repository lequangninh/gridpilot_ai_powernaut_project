from datetime import UTC, datetime

from shared_schemas import DeviceTelemetry, DeviceType

from device_adapters.base import DeviceCommandError, EnergyDeviceAdapter

_COMMAND_MAP = {
    "start_charging": "resumeCharging",
    "stop_charging": "pauseCharging",
    "set_power_target": "setDynamicCurrent",
}

_STATUS_MAP = {
    "charging": "ok",
    "idle": "ok",
    "plugged_in": "ok",
    "disconnected": "idle",
    "error": "fault",
}


class EVChargerAdapter(EnergyDeviceAdapter):
    """Normalizes an Easee-style payload:

    {"chargerId": "EV-12", "status": "charging", "powerKw": 7.2,
     "sessionEnergyKwh": 4.1, "evSocPercent": 42}
    """

    async def get_telemetry(self) -> DeviceTelemetry:
        raw = await self._fetch_raw()
        power_kw = float(raw.get("powerKw", 0.0))
        return DeviceTelemetry(
            device_id=self.device_id,
            device_type=DeviceType.EV_CHARGER,
            timestamp=datetime.now(UTC),
            power_kw=power_kw,
            status=_STATUS_MAP.get(raw.get("status", ""), "unknown"),
            metrics={
                "power_kw": power_kw,
                "session_energy_kwh": float(raw.get("sessionEnergyKwh", 0.0)),
                "ev_soc_percent": float(raw.get("evSocPercent", 0.0)),
            },
            raw=raw,
        )

    async def execute_command(self, command: str, value: float | None = None) -> bool:
        vendor_command = _COMMAND_MAP.get(command)
        if vendor_command is None:
            raise DeviceCommandError(f"EVChargerAdapter cannot execute command '{command}'")
        return await self._execute_raw(vendor_command, value)
