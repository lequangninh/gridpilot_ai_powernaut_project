from datetime import UTC, datetime

import structlog
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Device
from app.models import Telemetry as TelemetryRow
from app.services.event_bus import DEVICE_EVENTS_CHANNEL, publish_event
from device_adapters import SimulatedDeviceAdapter
from device_simulator import ProviderError, SimulatorRegistry
from shared_schemas import DeviceType
from telemetry_pipeline import has_rejected_readings, validate_and_normalize

logger = structlog.get_logger()


async def ingest_device(session: AsyncSession, registry: SimulatorRegistry, device: Device) -> None:
    """One tick of the telemetry pipeline for a single device: fetch (via the
    adapter) -> validate -> normalize -> persist (idempotent) -> publish.

    A provider failure (auth error, timeout) is caught here and recorded on
    the device without raising — the health monitor is what turns repeated
    failures into DEGRADED/OFFLINE status and an incident. A single fetch
    failure is not itself an incident; it's a normal, expected occurrence in
    a fleet of hundreds of devices.
    """
    external_id = device.external_id

    async def fetch_raw() -> dict:
        return await registry.fetch_raw(external_id)

    async def execute_raw(command: str, value: float | None) -> bool:
        return await registry.execute_raw(external_id, command, value)

    adapter = SimulatedDeviceAdapter(
        device_id=external_id,
        device_type=DeviceType(device.device_type),
        fetch_raw=fetch_raw,
        execute_raw=execute_raw,
    )

    try:
        telemetry = await adapter.get_telemetry()
    except ProviderError as exc:
        device.last_error = str(exc)
        device.last_error_at = datetime.now(UTC)
        logger.warning("device_fetch_failed", device_id=external_id, error=str(exc))
        return
    except Exception as exc:  # unexpected adapter/normalization bug — do not crash the tick loop
        device.last_error = f"unexpected_error: {exc}"
        device.last_error_at = datetime.now(UTC)
        logger.error("device_fetch_unexpected_error", device_id=external_id, error=str(exc))
        return

    readings = validate_and_normalize(telemetry)
    rejected = has_rejected_readings(readings)

    for reading in readings:
        stmt = (
            pg_insert(TelemetryRow)
            .values(
                device_id=device.id,
                timestamp=reading.timestamp,
                metric=reading.metric,
                value=reading.value,
                quality=reading.quality.value,
            )
            .on_conflict_do_nothing(index_elements=["device_id", "timestamp", "metric"])
        )
        await session.execute(stmt)

    device.last_seen_at = datetime.now(UTC)
    device.last_error = None
    device.has_rejected_readings = rejected

    if rejected:
        device.status = "data_quality_warning"
    elif device.status in ("offline", "degraded", "data_quality_warning"):
        device.status = "healthy"

    await publish_event(
        DEVICE_EVENTS_CHANNEL,
        {
            "device_id": external_id,
            "site_id": str(device.site_id),
            "device_type": device.device_type,
            "status": device.status,
            "power_kw": telemetry.power_kw,
            "metrics": telemetry.metrics,
            "timestamp": telemetry.timestamp.isoformat(),
        },
    )
