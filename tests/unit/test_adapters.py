import pytest
from device_adapters import BatteryAdapter, DeviceCommandError, EVChargerAdapter, SolarInverterAdapter


class _StubRaw:
    def __init__(self, payload):
        self.payload = payload
        self.executed = []

    async def fetch(self):
        return self.payload

    async def execute(self, command, value):
        self.executed.append((command, value))
        return True


async def test_battery_adapter_normalizes_tesla_style_payload():
    stub = _StubRaw({"device_type": "battery", "soc": 67, "charging_power_kw": 2.4, "temperature_c": 29.1})
    adapter = BatteryAdapter("bat-1", fetch_raw=stub.fetch, execute_raw=stub.execute)

    telemetry = await adapter.get_telemetry()

    assert telemetry.device_id == "bat-1"
    assert telemetry.metrics["soc_percent"] == 67.0
    assert telemetry.metrics["power_kw"] == 2.4
    assert telemetry.power_kw == 2.4


async def test_battery_adapter_translates_normalized_command_to_vendor_command():
    stub = _StubRaw({"device_type": "battery", "soc": 50, "charging_power_kw": 0})
    adapter = BatteryAdapter("bat-1", fetch_raw=stub.fetch, execute_raw=stub.execute)

    result = await adapter.execute_command("start_charging", 3.0)

    assert result is True
    assert stub.executed == [("START_CHARGING", 3.0)]


async def test_battery_adapter_rejects_unknown_command():
    stub = _StubRaw({"device_type": "battery", "soc": 50, "charging_power_kw": 0})
    adapter = BatteryAdapter("bat-1", fetch_raw=stub.fetch, execute_raw=stub.execute)

    with pytest.raises(DeviceCommandError):
        await adapter.execute_command("override_safety_limits")


async def test_solar_adapter_converts_watts_to_kilowatts():
    stub = _StubRaw({"solar_power": 4500, "unit": "W"})
    adapter = SolarInverterAdapter("solar-1", fetch_raw=stub.fetch, execute_raw=stub.execute)

    telemetry = await adapter.get_telemetry()

    assert telemetry.power_kw == 4.5


async def test_solar_adapter_has_no_controllable_commands():
    stub = _StubRaw({"solar_power": 100, "unit": "W"})
    adapter = SolarInverterAdapter("solar-1", fetch_raw=stub.fetch, execute_raw=stub.execute)

    with pytest.raises(DeviceCommandError):
        await adapter.execute_command("start_charging")


async def test_ev_charger_adapter_normalizes_easee_style_payload():
    stub = _StubRaw(
        {"chargerId": "ev-1", "status": "charging", "powerKw": 7.2, "sessionEnergyKwh": 4.1, "evSocPercent": 42}
    )
    adapter = EVChargerAdapter("ev-1", fetch_raw=stub.fetch, execute_raw=stub.execute)

    telemetry = await adapter.get_telemetry()

    assert telemetry.status == "ok"
    assert telemetry.metrics["ev_soc_percent"] == 42.0
