import structlog
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import async_session_factory
from app.registry import registry
from app.routers import customers, devices, fleet, incidents, optimization, sites
from app.services.fleet_bootstrap import bootstrap_fleet
from app.services.simulation_runner import SimulationRunner

logger = structlog.get_logger()
settings = get_settings()

simulation_runner = SimulationRunner()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with async_session_factory() as session:
        await bootstrap_fleet(session, registry)
    logger.info("fleet_bootstrapped", sites=len(registry.sites), devices=len(registry.all_device_ids()))

    simulation_runner.start()
    logger.info("simulation_runner_started", tick_seconds=settings.simulator_tick_seconds)

    yield

    await simulation_runner.stop()


app = FastAPI(title="GridPilot AI", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(customers.router)
app.include_router(sites.router)
app.include_router(devices.router)
app.include_router(optimization.router)
app.include_router(incidents.router)
app.include_router(fleet.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
