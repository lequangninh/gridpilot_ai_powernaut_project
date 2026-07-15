from optimization_engine import (
    BatteryConstraints,
    EVConstraints,
    default_price_curve_eur_per_kwh,
    load_forecast_kw,
    solar_forecast_kw,
    solve_battery_ev_schedule,
)


def _default_inputs(horizon_hours=24):
    prices = default_price_curve_eur_per_kwh(horizon_hours)
    solar = solar_forecast_kw(6.0, horizon_hours, start_hour=0)
    load = load_forecast_kw(1.2, horizon_hours, start_hour=0)
    battery = BatteryConstraints(capacity_kwh=10.0, soc_initial=0.3, max_charge_kw=5.0, max_discharge_kw=5.0)
    return prices, solar, load, battery


def test_optimized_cost_is_never_worse_than_baseline():
    prices, solar, load, battery = _default_inputs()
    ev = EVConstraints(battery_capacity_kwh=60.0, soc_initial=0.35, required_soc=0.8, departure_hour=7, max_power_kw=7.4)

    result = solve_battery_ev_schedule(prices, solar, load, battery, ev, start_hour=0)

    assert result.optimized_cost_eur <= result.baseline_cost_eur
    assert result.savings_eur >= 0


def test_battery_soc_never_exceeds_configured_bounds():
    prices, solar, load, battery = _default_inputs()
    result = solve_battery_ev_schedule(prices, solar, load, battery, ev=None, start_hour=0)

    for step in result.schedule:
        assert battery.soc_min * 100 - 0.5 <= step.soc_percent <= battery.soc_max * 100 + 0.5


def test_battery_power_never_exceeds_max_charge_or_discharge():
    prices, solar, load, battery = _default_inputs()
    result = solve_battery_ev_schedule(prices, solar, load, battery, ev=None, start_hour=0)

    for step in result.schedule:
        assert -battery.max_discharge_kw - 1e-6 <= step.battery_power_kw <= battery.max_charge_kw + 1e-6


def test_ev_reaches_required_soc_by_departure():
    prices, solar, load, battery = _default_inputs()
    ev = EVConstraints(battery_capacity_kwh=60.0, soc_initial=0.35, required_soc=0.8, departure_hour=6, max_power_kw=7.4)

    result = solve_battery_ev_schedule(prices, solar, load, battery, ev, start_hour=0)

    energy_delivered = sum(step.ev_power_kw for step in result.schedule[: ev.departure_hour])
    required_energy = (ev.required_soc - ev.soc_initial) * ev.battery_capacity_kwh
    # LP solver tolerance (HiGHS), not exact arithmetic — allow a small slack.
    assert energy_delivered >= required_energy - 1e-2


def test_ev_never_charges_after_departure():
    prices, solar, load, battery = _default_inputs()
    ev = EVConstraints(battery_capacity_kwh=60.0, soc_initial=0.35, required_soc=0.8, departure_hour=5, max_power_kw=7.4)

    result = solve_battery_ev_schedule(prices, solar, load, battery, ev, start_hour=0)

    for step in result.schedule[ev.departure_hour :]:
        assert step.ev_power_kw == 0.0


def test_optimizer_handles_zero_solar_and_no_ev():
    prices = default_price_curve_eur_per_kwh(24)
    load = load_forecast_kw(1.0, 24)
    battery = BatteryConstraints(capacity_kwh=10.0, soc_initial=0.5, max_charge_kw=5.0, max_discharge_kw=5.0)

    result = solve_battery_ev_schedule(prices, [0.0] * 24, load, battery, ev=None, start_hour=0)

    assert len(result.schedule) == 24
    assert result.optimized_cost_eur <= result.baseline_cost_eur
