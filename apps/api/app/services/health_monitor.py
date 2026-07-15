from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Device, Incident
from app.services.event_bus import DEVICE_EVENTS_CHANNEL, INCIDENT_EVENTS_CHANNEL, publish_event

settings = get_settings()

_OPEN_INCIDENT_STATUSES = ("open", "investigating", "awaiting_approval")


async def check_device_health(session: AsyncSession, device: Device) -> None:
    """Marks a device DEGRADED/OFFLINE when it hasn't reported within its
    expected interval and opens an incident the AI agent will investigate.
    See docs/reliability.md Scenario A.
    """
    if device.last_seen_at is None:
        return  # never reported yet — still within startup grace period

    age_seconds = (datetime.now(UTC) - device.last_seen_at).total_seconds()
    degraded_threshold = device.expected_interval_seconds * settings.device_degraded_missed_intervals
    offline_threshold = degraded_threshold * 2

    if age_seconds >= offline_threshold:
        new_status = "offline"
    elif age_seconds >= degraded_threshold:
        new_status = "degraded"
    else:
        return  # reporting within its expected window

    if device.status != new_status:
        device.status = new_status
        await publish_event(DEVICE_EVENTS_CHANNEL, {"device_id": device.external_id, "status": new_status})

    existing = await session.execute(
        select(Incident).where(Incident.device_id == device.id, Incident.status.in_(_OPEN_INCIDENT_STATUSES))
    )
    if existing.scalar_one_or_none() is not None:
        return

    severity = "high" if new_status == "offline" else "medium"
    incident = Incident(
        device_id=device.id,
        severity=severity,
        status="open",
        title=f"No telemetry received for {int(age_seconds // 60)} minutes",
    )
    session.add(incident)
    await session.flush()
    await publish_event(
        INCIDENT_EVENTS_CHANNEL,
        {"incident_id": str(incident.id), "device_id": device.external_id, "severity": severity, "status": "open"},
    )
