import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.models import Customer, Device, Incident, Site
from app.services.health_monitor import check_device_health


async def _make_device(session, last_seen_delta_seconds, expected_interval=60):
    customer = Customer(name="Test Co")
    session.add(customer)
    await session.flush()
    site = Site(customer_id=customer.id, name="Site A")
    session.add(site)
    await session.flush()
    device = Device(
        site_id=site.id,
        provider="Tesla",
        device_type="battery",
        external_id=f"dev-{uuid.uuid4()}",
        status="healthy",
        expected_interval_seconds=expected_interval,
        last_seen_at=datetime.now(UTC) - timedelta(seconds=last_seen_delta_seconds),
    )
    session.add(device)
    await session.commit()
    await session.refresh(device)
    return device


async def test_device_within_expected_interval_stays_healthy(db_session):
    device = await _make_device(db_session, last_seen_delta_seconds=10, expected_interval=60)
    await check_device_health(db_session, device)
    assert device.status == "healthy"


async def test_device_past_degraded_threshold_flips_to_degraded(db_session):
    # 3x the 60s interval = 180s degraded threshold (default config)
    device = await _make_device(db_session, last_seen_delta_seconds=200, expected_interval=60)
    await check_device_health(db_session, device)
    assert device.status == "degraded"


async def test_device_past_offline_threshold_flips_to_offline(db_session):
    # 2x the degraded threshold = 360s offline threshold
    device = await _make_device(db_session, last_seen_delta_seconds=400, expected_interval=60)
    await check_device_health(db_session, device)
    assert device.status == "offline"


async def test_offline_device_creates_an_incident(db_session):
    """docs/reliability.md Scenario A."""
    device = await _make_device(db_session, last_seen_delta_seconds=1200, expected_interval=60)
    await check_device_health(db_session, device)
    await db_session.commit()

    result = await db_session.execute(select(Incident).where(Incident.device_id == device.id))
    incidents = result.scalars().all()
    assert len(incidents) == 1
    assert incidents[0].severity == "high"
    assert incidents[0].status == "open"


async def test_repeated_health_checks_do_not_duplicate_incidents(db_session):
    device = await _make_device(db_session, last_seen_delta_seconds=1200, expected_interval=60)
    await check_device_health(db_session, device)
    await check_device_health(db_session, device)
    await db_session.commit()

    result = await db_session.execute(select(Incident).where(Incident.device_id == device.id))
    assert len(result.scalars().all()) == 1
