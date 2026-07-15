from shared_schemas import DeviceTelemetry, DeviceType

from device_adapters.base import EnergyDeviceAdapter, ExecuteRaw, FetchRaw
from device_adapters.battery import BatteryAdapter
from device_adapters.ev_charger import EVChargerAdapter
from device_adapters.heat_pump import HeatPumpAdapter
from device_adapters.meter import MeterAdapter
from device_adapters.solar_inverter import SolarInverterAdapter

_ADAPTER_BY_TYPE: dict[DeviceType, type[EnergyDeviceAdapter]] = {
    DeviceType.BATTERY: BatteryAdapter,
    DeviceType.EV_CHARGER: EVChargerAdapter,
    DeviceType.SOLAR: SolarInverterAdapter,
    DeviceType.HEAT_PUMP: HeatPumpAdapter,
    DeviceType.METER: MeterAdapter,
}


class SimulatedDeviceAdapter(EnergyDeviceAdapter):
    """Adapter used for every device in the digital twin.

    It delegates to the same vendor-specific normalization logic real adapters
    use (``BatteryAdapter``, ``EVChargerAdapter``, ...) so the simulated fleet
    exercises the exact code path a production fleet would. Only the data
    source is different: ``fetch_raw``/``execute_raw`` are bound to an
    in-process device simulator instead of an HTTP client.
    """

    def __init__(
        self,
        device_id: str,
        device_type: DeviceType,
        fetch_raw: FetchRaw,
        execute_raw: ExecuteRaw,
    ):
        super().__init__(device_id, fetch_raw, execute_raw)
        inner_cls = _ADAPTER_BY_TYPE.get(device_type)
        if inner_cls is None:
            raise ValueError(f"No simulated adapter registered for device type '{device_type}'")
        self._inner = inner_cls(device_id, fetch_raw, execute_raw)

    async def get_telemetry(self) -> DeviceTelemetry:
        return await self._inner.get_telemetry()

    async def execute_command(self, command: str, value: float | None = None) -> bool:
        return await self._inner.execute_command(command, value)
