from datetime import UTC, datetime

from shared_schemas import DeviceTelemetry, DeviceType

from device_adapters.base import DeviceCommandError, EnergyDeviceAdapter


class GenericModbusAdapter(EnergyDeviceAdapter):
    """Reference adapter for register-based devices that speak Modbus TCP/RTU
    instead of a vendor cloud API.

    Demonstrates that the adapter interface is not tied to "vendor has an HTTP
    API" — ``fetch_raw``/``execute_raw`` can equally wrap a Modbus register
    read/write. A real implementation would decode ``register_map`` entries
    (e.g. via pymodbus); this reference version documents the mapping and
    normalizes whatever register values ``fetch_raw`` already resolved to
    named fields, since register decoding is manufacturer/firmware specific
    and out of scope for the MVP.
    """

    #: holding-register address -> normalized field name, documented so a real
    #: implementation only needs to fill in decoding, not redesign the adapter.
    register_map = {
        0x0001: "power_kw",
        0x0002: "status_code",
    }

    async def get_telemetry(self) -> DeviceTelemetry:
        raw = await self._fetch_raw()
        power_kw = float(raw.get("power_kw", 0.0))
        return DeviceTelemetry(
            device_id=self.device_id,
            device_type=DeviceType(raw.get("device_type", DeviceType.METER)),
            timestamp=datetime.now(UTC),
            power_kw=power_kw,
            status="ok" if raw.get("status_code", 0) == 0 else "fault",
            metrics={"power_kw": power_kw},
            raw=raw,
        )

    async def execute_command(self, command: str, value: float | None = None) -> bool:
        if command != "set_power_target":
            raise DeviceCommandError(f"GenericModbusAdapter cannot execute command '{command}'")
        return await self._execute_raw("write_register:0x0003", value)
