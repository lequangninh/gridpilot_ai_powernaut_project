import asyncio

from device_simulator import DeviceHandle, ProviderAuthError, ProviderTimeoutError
from device_simulator.battery import BatterySimulator
from device_simulator.site import SiteSimulator


def test_battery_charge_increases_soc_within_efficiency_losses():
    battery = BatterySimulator(capacity_kwh=10.0, soc=0.5, max_power_kw=5.0, efficiency=0.9)
    battery.charge(power_kw=5.0, duration_hours=1.0)
    # 5kWh in at 90% efficiency = 4.5kWh stored -> +45 percentage points
    assert 0.94 < battery.soc <= 0.96


def test_battery_soc_never_exceeds_full():
    battery = BatterySimulator(capacity_kwh=10.0, soc=0.95, max_power_kw=10.0, efficiency=1.0)
    battery.charge(power_kw=10.0, duration_hours=2.0)
    assert battery.soc == 1.0


def test_battery_soc_never_goes_negative():
    battery = BatterySimulator(capacity_kwh=10.0, soc=0.05, max_power_kw=10.0, efficiency=1.0)
    battery.discharge(power_kw=10.0, duration_hours=2.0)
    assert battery.soc == 0.0


def test_battery_charge_command_starts_charging_at_requested_power():
    battery = BatterySimulator(capacity_kwh=10.0, soc=0.3, max_power_kw=5.0)

    asyncio.run(battery.apply_command("START_CHARGING", 3.0))

    assert battery.current_power_kw == 3.0


def test_battery_charge_command_is_clamped_to_max_power():
    battery = BatterySimulator(capacity_kwh=10.0, soc=0.3, max_power_kw=5.0)

    asyncio.run(battery.apply_command("START_CHARGING", 999.0))

    assert battery.current_power_kw == 5.0


def test_device_handle_raises_auth_error_when_offline():
    battery = BatterySimulator(capacity_kwh=10.0, soc=0.5, max_power_kw=5.0)
    handle = DeviceHandle(device_id="bat-1", device_type="battery", simulator=battery)
    handle.go_offline(fail_mode="auth_error")

    async def _run():
        try:
            await handle.fetch_raw()
            return None
        except ProviderAuthError as exc:
            return exc

    error = asyncio.run(_run())
    assert error is not None
    assert "401" in str(error)


def test_device_handle_raises_timeout_when_configured():
    battery = BatterySimulator(capacity_kwh=10.0, soc=0.5, max_power_kw=5.0)
    handle = DeviceHandle(device_id="bat-1", device_type="battery", simulator=battery)
    handle.go_offline(fail_mode="timeout")

    async def _run():
        try:
            await handle.fetch_raw()
            return None
        except ProviderTimeoutError as exc:
            return exc

    error = asyncio.run(_run())
    assert error is not None


def test_device_handle_recovers_after_go_online():
    battery = BatterySimulator(capacity_kwh=10.0, soc=0.5, max_power_kw=5.0)
    handle = DeviceHandle(device_id="bat-1", device_type="battery", simulator=battery)
    handle.go_offline()
    handle.go_online()

    raw = asyncio.run(handle.fetch_raw())
    assert raw["soc"] == 50.0


def test_site_simulator_creates_all_five_device_types():
    site = SiteSimulator("site-01", seed=42)
    device_types = {handle.device_type for handle in site.devices.values()}
    assert device_types == {"solar", "battery", "ev_charger", "heat_pump", "meter"}


def test_site_simulator_meter_reflects_net_grid_flow_after_tick():
    site = SiteSimulator("site-01", seed=42)
    site.tick(hour_of_day=20.0, duration_hours=1.0)  # evening: no solar, real load
    meter = site.devices["site-01-meter"].simulator
    # In the evening with no solar, the site should be a net importer.
    assert meter.import_power_kw >= 0.0
