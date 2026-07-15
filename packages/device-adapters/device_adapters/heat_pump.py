from datetime import UTC, datetime

from shared_schemas import DeviceTelemetry, DeviceType

from device_adapters.base import DeviceCommandError, EnergyDeviceAdapter

_COMMAND_MAP = {
    "set_power_target": "set_target_power_kw",
}


class HeatPumpAdapter(EnergyDeviceAdapter):
    """Normalizes a generic heat-pump payload:

    {"device_type": "heat_pump", "power_draw_kw": 1.8, "flow_temp_c": 45.0,
     "target_room_temp_c": 21.0}
    """

    async def get_telemetry(self) -> DeviceTelemetry:
        raw = await self._fetch_raw()
        power_kw = float(raw.get("power_draw_kw", 0.0))
        return DeviceTelemetry(
            device_id=self.device_id,
            device_type=DeviceType.HEAT_PUMP,
            timestamp=datetime.now(UTC),
            power_kw=power_kw,
            status="ok",
            metrics={
                "power_kw": power_kw,
                "flow_temp_c": float(raw.get("flow_temp_c", 0.0)),
                "target_room_temp_c": float(raw.get("target_room_temp_c", 0.0)),
            },
            raw=raw,
        )

    async def execute_command(self, command: str, value: float | None = None) -> bool:
        vendor_command = _COMMAND_MAP.get(command)
        if vendor_command is None:
            raise DeviceCommandError(f"HeatPumpAdapter cannot execute command '{command}'")
        return await self._execute_raw(vendor_command, value)
