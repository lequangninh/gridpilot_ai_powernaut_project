import asyncio

import structlog
from sqlalchemy import select

from app.config import get_settings
from app.db import async_session_factory
from app.models import Device
from app.registry import registry
from app.services.agent_runner import investigate_open_incidents
from app.services.health_monitor import check_device_health
from app.services.ingestion import ingest_device

logger = structlog.get_logger()
settings = get_settings()


class SimulationRunner:
    """Background loop: tick every simulated device -> ingest telemetry ->
    run health checks -> let the AI agent investigate any open incidents.
    One loop keeps the whole demo "alive" without a separate scheduler.
    """

    def __init__(self):
        self._task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()

    def start(self) -> None:
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task is not None:
            await self._task

    async def _loop(self) -> None:
        tick_seconds = settings.simulator_tick_seconds
        while not self._stop_event.is_set():
            try:
                await self._tick(tick_seconds)
            except Exception:
                logger.exception("simulation_tick_failed")
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=tick_seconds)
            except asyncio.TimeoutError:
                pass

    async def _tick(self, tick_seconds: int) -> None:
        registry.tick_all(duration_hours=tick_seconds / 3600.0)

        async with async_session_factory() as session:
            devices = (await session.execute(select(Device))).scalars().all()
            for device in devices:
                await ingest_device(session, registry, device)
            await session.commit()

            for device in devices:
                await check_device_health(session, device)
            await session.commit()

        await investigate_open_incidents()
