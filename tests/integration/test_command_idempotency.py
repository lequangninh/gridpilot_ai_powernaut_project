import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.models import Command, Customer, Device, Site


async def _make_device(session):
    customer = Customer(name="Test Co")
    session.add(customer)
    await session.flush()
    site = Site(customer_id=customer.id, name="Site A")
    session.add(site)
    await session.flush()
    device = Device(
        site_id=site.id, provider="Easee", device_type="ev_charger", external_id=f"dev-{uuid.uuid4()}", status="healthy"
    )
    session.add(device)
    await session.commit()
    await session.refresh(device)
    return device


async def _insert_command(session, device_id, idempotency_key):
    """Mirrors the exact INSERT ... ON CONFLICT DO NOTHING the
    /devices/{id}/commands endpoint uses — see apps/api/app/routers/devices.py.
    """
    stmt = (
        pg_insert(Command)
        .values(
            id=uuid.uuid4(),
            device_id=device_id,
            command_type="start_charging",
            value=None,
            idempotency_key=idempotency_key,
            status="pending",
            requested_at=datetime.now(UTC),
        )
        .on_conflict_do_nothing(index_elements=["idempotency_key"])
        .returning(Command.id)
    )
    result = await session.execute(stmt)
    await session.commit()
    return result.scalar_one_or_none()


async def test_first_command_with_a_key_is_inserted(db_session):
    device = await _make_device(db_session)
    inserted_id = await _insert_command(db_session, device.id, "key-1")
    assert inserted_id is not None


async def test_duplicate_idempotency_key_is_not_re_executed(db_session):
    """docs/reliability.md Scenario C: two identical commands, one execution."""
    device = await _make_device(db_session)
    first_id = await _insert_command(db_session, device.id, "key-dup")
    second_id = await _insert_command(db_session, device.id, "key-dup")

    assert first_id is not None
    assert second_id is None  # duplicate — ignored, no new row

    result = await db_session.execute(select(Command).where(Command.idempotency_key == "key-dup"))
    assert len(result.scalars().all()) == 1


async def test_different_keys_each_get_their_own_command(db_session):
    device = await _make_device(db_session)
    await _insert_command(db_session, device.id, "key-a")
    await _insert_command(db_session, device.id, "key-b")

    result = await db_session.execute(select(Command).where(Command.device_id == device.id))
    assert len(result.scalars().all()) == 2
