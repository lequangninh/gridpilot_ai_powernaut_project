from datetime import UTC, datetime

from shared_schemas import DeviceTelemetry, DeviceType

from device_adapters.base import DeviceCommandError, EnergyDeviceAdapter


class MeterAdapter(EnergyDeviceAdapter):
    """Normalizes a smart-meter payload:

    {"import_power_kw": 1.2, "export_power_kw": 0.0, "voltage_v": 231.0}
    """

    async def get_telemetry(self) -> DeviceTelemetry:
        raw = await self._fetch_raw()
        import_kw = float(raw.get("import_power_kw", 0.0))
        export_kw = float(raw.get("export_power_kw", 0.0))
        net_kw = import_kw - export_kw
        return DeviceTelemetry(
            device_id=self.device_id,
            device_type=DeviceType.METER,
            timestamp=datetime.now(UTC),
            power_kw=net_kw,
            status="ok",
            metrics={
                "import_power_kw": import_kw,
                "export_power_kw": export_kw,
                "net_power_kw": net_kw,
                "voltage_v": float(raw.get("voltage_v", 0.0)),
            },
            raw=raw,
        )

    async def execute_command(self, command: str, value: float | None = None) -> bool:
        raise DeviceCommandError("MeterAdapter is read-only")
