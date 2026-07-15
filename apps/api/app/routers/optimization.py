import math
import uuid
from dataclasses import asdict
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import OptimizationPlan, Site
from app.registry import registry
from app.schemas import OptimizationPlanOut, OptimizationRunRequest
from optimization_engine import (
    BatteryConstraints,
    EVConstraints,
    default_price_curve_eur_per_kwh,
    load_forecast_kw,
    solar_forecast_kw,
    solve_battery_ev_schedule,
)

router = APIRouter(prefix="/api/v1/optimization", tags=["optimization"])

EV_DEPARTURE_HOUR_OF_DAY = 7  # 07:00 local


@router.post("/run", response_model=OptimizationPlanOut, status_code=201)
async def run_optimization(payload: OptimizationRunRequest, session: AsyncSession = Depends(get_db)):
    site = await session.get(Site, payload.site_id)
    if site is None:
        raise HTTPException(404, "site not found")

    site_sim = registry.sites.get(str(site.id))
    if site_sim is None:
        raise HTTPException(409, "site has no active simulated devices yet")

    battery_sim = site_sim.devices[f"{site.id}-battery"].simulator
    ev_sim = site_sim.devices[f"{site.id}-ev"].simulator
    solar_sim = site_sim.devices[f"{site.id}-solar"].simulator

    current_hour = registry.hour_of_day()
    start_hour = math.floor(current_hour)

    prices = default_price_curve_eur_per_kwh(payload.horizon_hours)
    solar = solar_forecast_kw(solar_sim.peak_power_kw, payload.horizon_hours, start_hour=start_hour)
    load = load_forecast_kw(site_sim.base_load_kw, payload.horizon_hours, start_hour=start_hour)

    battery = BatteryConstraints(
        capacity_kwh=battery_sim.capacity_kwh,
        soc_initial=battery_sim.soc,
        max_charge_kw=battery_sim.max_power_kw,
        max_discharge_kw=battery_sim.max_power_kw,
        efficiency=battery_sim.efficiency,
    )

    departure_offset = (EV_DEPARTURE_HOUR_OF_DAY - start_hour) % 24
    if departure_offset == 0:
        departure_offset = 24
    ev = EVConstraints(
        battery_capacity_kwh=ev_sim.battery_capacity_kwh,
        soc_initial=ev_sim.ev_soc,
        required_soc=ev_sim.target_soc,
        departure_hour=min(departure_offset, payload.horizon_hours),
        max_power_kw=ev_sim.max_power_kw,
    )

    result = solve_battery_ev_schedule(prices, solar, load, battery, ev, start_hour=start_hour)

    now = datetime.now(UTC)
    plan = OptimizationPlan(
        site_id=site.id,
        start_time=now,
        end_time=now + timedelta(hours=payload.horizon_hours),
        baseline_cost_eur=result.baseline_cost_eur,
        optimized_cost_eur=result.optimized_cost_eur,
        projected_savings_eur=result.savings_eur,
        grid_peak_reduction_pct=result.grid_peak_reduction_pct,
        self_consumption_increase_pct=result.self_consumption_increase_pct,
        schedule=[asdict(step) | {"timestamp": (now + timedelta(hours=i)).isoformat()} for i, step in enumerate(result.schedule)],
        status="active",
    )
    session.add(plan)
    await session.commit()
    await session.refresh(plan)
    return plan


@router.get("/{plan_id}", response_model=OptimizationPlanOut)
async def get_optimization_plan(plan_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    plan = await session.get(OptimizationPlan, plan_id)
    if plan is None:
        raise HTTPException(404, "optimization plan not found")
    return plan
