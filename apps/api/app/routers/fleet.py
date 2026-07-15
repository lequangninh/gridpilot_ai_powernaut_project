from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Device
from app.registry import registry
from app.schemas import FleetSummaryOut

router = APIRouter(prefix="/api/v1/fleet", tags=["fleet"])


@router.get("/summary", response_model=FleetSummaryOut)
async def fleet_summary(session: AsyncSession = Depends(get_db)):
    devices = (await session.execute(select(Device))).scalars().all()
    healthy = sum(1 for d in devices if d.status == "healthy")
    warning = sum(1 for d in devices if d.status in ("degraded", "data_quality_warning"))
    down = sum(1 for d in devices if d.status == "offline")

    hour = registry.hour_of_day()
    solar_kw = 0.0
    battery_discharge_kw = 0.0
    grid_kw = 0.0
    flexible_kw = 0.0

    for site_id, site_sim in registry.sites.items():
        solar_sim = site_sim.devices[f"{site_id}-solar"].simulator
        battery_sim = site_sim.devices[f"{site_id}-battery"].simulator
        meter_sim = site_sim.devices[f"{site_id}-meter"].simulator
        ev_sim = site_sim.devices[f"{site_id}-ev"].simulator

        solar_kw += solar_sim.current_output_kw(hour)
        if battery_sim.current_power_kw < 0:
            battery_discharge_kw += -battery_sim.current_power_kw
        grid_kw += meter_sim.import_power_kw
        flexible_kw += battery_sim.max_power_kw + ev_sim.max_power_kw

    return FleetSummaryOut(
        total_devices=len(devices),
        healthy=healthy,
        warning=warning,
        down=down,
        solar_generation_kw=round(solar_kw, 1),
        battery_discharge_kw=round(battery_discharge_kw, 1),
        grid_consumption_kw=round(grid_kw, 1),
        flexible_capacity_kw=round(flexible_kw, 1),
    )
