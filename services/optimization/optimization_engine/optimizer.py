from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import linprog


@dataclass
class BatteryConstraints:
    capacity_kwh: float
    soc_initial: float  # fraction 0-1
    soc_min: float = 0.1
    soc_max: float = 1.0
    max_charge_kw: float = 5.0
    max_discharge_kw: float = 5.0
    efficiency: float = 0.95


@dataclass
class EVConstraints:
    battery_capacity_kwh: float
    soc_initial: float  # fraction 0-1
    required_soc: float  # fraction 0-1, must be reached by departure_hour
    departure_hour: int  # index into the horizon (0-based)
    max_power_kw: float = 7.4


@dataclass
class ScheduleStep:
    hour: int
    price_eur_per_kwh: float
    battery_power_kw: float  # positive = charging, negative = discharging
    ev_power_kw: float
    grid_power_kw: float
    soc_percent: float


@dataclass
class OptimizationResult:
    schedule: list[ScheduleStep]
    baseline_cost_eur: float
    optimized_cost_eur: float
    savings_eur: float
    savings_pct: float
    grid_peak_reduction_pct: float
    self_consumption_increase_pct: float


def _grid_import_series(
    charge: np.ndarray, discharge: np.ndarray, ev: np.ndarray, load: np.ndarray, solar: np.ndarray
) -> np.ndarray:
    net = load + charge - discharge + ev - solar
    return np.maximum(net, 0.0)


def _self_consumption_pct(
    charge: np.ndarray, ev: np.ndarray, load: np.ndarray, solar: np.ndarray, discharge: np.ndarray
) -> float:
    onsite_use = np.minimum(solar, load + charge + ev - discharge).clip(min=0.0)
    total_solar = solar.sum()
    if total_solar <= 0:
        return 0.0
    return float(onsite_use.sum() / total_solar * 100.0)


def _naive_baseline(
    prices: list[float], solar: list[float], load: list[float], ev: EVConstraints | None
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The "do nothing smart" baseline: battery stays idle, EV charges at max
    power the moment it's available until it reaches its required SoC,
    ignoring price entirely. This is what the customer's fleet does today
    without GridPilot AI's optimizer.
    """
    T = len(prices)
    charge = np.zeros(T)
    discharge = np.zeros(T)
    ev_power = np.zeros(T)
    if ev is not None:
        energy_needed = max(0.0, (ev.required_soc - ev.soc_initial) * ev.battery_capacity_kwh)
        for t in range(min(ev.departure_hour, T)):
            if energy_needed <= 0:
                break
            step_energy = min(ev.max_power_kw, energy_needed)
            ev_power[t] = step_energy
            energy_needed -= step_energy
    return charge, discharge, ev_power


def solve_battery_ev_schedule(
    prices: list[float],
    solar_kw: list[float],
    load_kw: list[float],
    battery: BatteryConstraints,
    ev: EVConstraints | None = None,
    start_hour: int = 0,
) -> OptimizationResult:
    """Minimize grid energy cost over the horizon subject to battery SoC
    bounds, power limits, and (if present) the EV ready-by-departure
    constraint. See docs/adr/003-scipy-lp-optimizer.md for the formulation.
    """
    T = len(prices)
    prices_arr = np.array(prices)
    solar_arr = np.array(solar_kw)
    load_arr = np.array(load_kw)
    dt = 1.0  # hourly resolution

    # Decision variables per hour: [charge_t, discharge_t, ev_t, grid_import_t],
    # plus one shared "peak" variable used to also flatten the load curve —
    # see the peak-shaving note below.
    n_vars = 4 * T + 1
    peak_var = 4 * T

    def idx(var: str, t: int) -> int:
        offset = {"charge": 0, "discharge": 1, "ev": 2, "grid": 3}[var]
        return offset * T + t

    # Minimizing cost alone can *increase* the peak: charging the battery and
    # the EV in the same cheapest hour is cost-optimal but stacks two loads
    # into one spike. Adding a small weight on a shared "peak" variable
    # (bounded above every hour's grid import) makes the optimizer break ties
    # between equally-cheap hours in favor of spreading load — grid cost
    # still dominates the objective by an order of magnitude.
    peak_penalty_weight = 1.0 * float(np.mean(prices_arr))
    c = np.zeros(n_vars)
    for t in range(T):
        c[idx("grid", t)] = prices_arr[t]
    c[peak_var] = peak_penalty_weight

    A_ub = []
    b_ub = []

    # Grid balance: charge - discharge + ev - grid <= solar - load
    for t in range(T):
        row = np.zeros(n_vars)
        row[idx("charge", t)] = 1
        row[idx("discharge", t)] = -1
        row[idx("ev", t)] = 1
        row[idx("grid", t)] = -1
        A_ub.append(row)
        b_ub.append(solar_arr[t] - load_arr[t])

    # peak >= grid_import_t for every hour
    for t in range(T):
        row = np.zeros(n_vars)
        row[idx("grid", t)] = 1
        row[peak_var] = -1
        A_ub.append(row)
        b_ub.append(0.0)

    # SoC upper/lower bounds (cumulative energy balance from soc_initial)
    cap = battery.capacity_kwh
    eff = battery.efficiency
    upper_budget = (battery.soc_max - battery.soc_initial) * cap
    lower_budget = (battery.soc_initial - battery.soc_min) * cap
    for t in range(T):
        row_upper = np.zeros(n_vars)
        row_lower = np.zeros(n_vars)
        for k in range(t + 1):
            row_upper[idx("charge", k)] += eff * dt
            row_upper[idx("discharge", k)] -= (dt / eff)
            row_lower[idx("charge", k)] -= eff * dt
            row_lower[idx("discharge", k)] += (dt / eff)
        A_ub.append(row_upper)
        b_ub.append(upper_budget)
        A_ub.append(row_lower)
        b_ub.append(lower_budget)

    # EV must reach required SoC by departure_hour
    if ev is not None:
        energy_needed = max(0.0, (ev.required_soc - ev.soc_initial) * ev.battery_capacity_kwh)
        row = np.zeros(n_vars)
        for t in range(min(ev.departure_hour, T)):
            row[idx("ev", t)] = -dt
        A_ub.append(row)
        b_ub.append(-energy_needed)
        # EV cannot draw power after departure
        for t in range(ev.departure_hour, T):
            row = np.zeros(n_vars)
            row[idx("ev", t)] = 1
            A_ub.append(row)
            b_ub.append(0.0)

    bounds = []
    for t in range(T):
        bounds.append((0, battery.max_charge_kw))
    for t in range(T):
        bounds.append((0, battery.max_discharge_kw))
    for t in range(T):
        bounds.append((0, ev.max_power_kw if ev is not None else 0.0))
    for t in range(T):
        bounds.append((0, None))
    bounds.append((0, None))  # peak

    result = linprog(c, A_ub=np.array(A_ub), b_ub=np.array(b_ub), bounds=bounds, method="highs")
    if not result.success:
        raise RuntimeError(f"Optimization failed to converge: {result.message}")

    x = result.x
    charge = x[0:T]
    discharge = x[T : 2 * T]
    ev_power = x[2 * T : 3 * T]
    grid_import = x[3 * T : 4 * T]

    optimized_cost = float(np.dot(prices_arr, grid_import))

    base_charge, base_discharge, base_ev = _naive_baseline(prices, solar_kw, load_kw, ev)
    base_grid = _grid_import_series(base_charge, base_discharge, base_ev, load_arr, solar_arr)
    baseline_cost = float(np.dot(prices_arr, base_grid))

    savings = baseline_cost - optimized_cost
    savings_pct = (savings / baseline_cost * 100.0) if baseline_cost > 0 else 0.0

    baseline_peak = float(base_grid.max()) if T > 0 else 0.0
    optimized_peak = float(grid_import.max()) if T > 0 else 0.0
    peak_reduction_pct = (
        (baseline_peak - optimized_peak) / baseline_peak * 100.0 if baseline_peak > 0 else 0.0
    )

    baseline_self_consumption = _self_consumption_pct(base_charge, base_ev, load_arr, solar_arr, base_discharge)
    optimized_self_consumption = _self_consumption_pct(charge, ev_power, load_arr, solar_arr, discharge)
    self_consumption_increase = optimized_self_consumption - baseline_self_consumption

    soc = battery.soc_initial
    schedule = []
    for t in range(T):
        soc += (charge[t] * eff - discharge[t] / eff) * dt / cap
        soc = min(max(soc, 0.0), 1.0)
        schedule.append(
            ScheduleStep(
                hour=(start_hour + t) % 24,
                price_eur_per_kwh=round(float(prices_arr[t]), 4),
                battery_power_kw=round(float(charge[t] - discharge[t]), 3),
                ev_power_kw=round(float(ev_power[t]), 3),
                grid_power_kw=round(float(grid_import[t]), 3),
                soc_percent=round(soc * 100, 2),
            )
        )

    return OptimizationResult(
        schedule=schedule,
        baseline_cost_eur=round(baseline_cost, 2),
        optimized_cost_eur=round(optimized_cost, 2),
        savings_eur=round(savings, 2),
        savings_pct=round(savings_pct, 2),
        grid_peak_reduction_pct=round(peak_reduction_pct, 2),
        self_consumption_increase_pct=round(self_consumption_increase, 2),
    )
