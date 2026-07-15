import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.db import get_db
from app.models import Command, Device
from app.models import Telemetry as TelemetryRow
from app.registry import registry
from app.schemas import CommandCreate, CommandOut, DeviceOut, TelemetryPointOut
from app.services.event_bus import DEVICE_EVENTS_CHANNEL, INCIDENT_EVENTS_CHANNEL, subscribe
from device_adapters import SimulatedDeviceAdapter
from shared_schemas import DeviceType

router = APIRouter(prefix="/api/v1/devices", tags=["devices"])


@router.get("", response_model=list[DeviceOut])
async def list_devices(site_id: uuid.UUID | None = None, session: AsyncSession = Depends(get_db)):
    query = select(Device)
    if site_id is not None:
        query = query.where(Device.site_id == site_id)
    result = await session.execute(query)
    return result.scalars().all()


@router.get("/stream")
async def stream_devices():
    """SSE stream fanning out live device + incident updates. See
    docs/adr/002-sse-over-websocket.md.
    """

    async def event_generator():
        import asyncio
        import json

        queue: asyncio.Queue = asyncio.Queue()

        async def pump(channel: str, event_name: str):
            async for message in subscribe(channel):
                await queue.put({"event": event_name, "data": json.dumps(message)})

        tasks = [
            asyncio.create_task(pump(DEVICE_EVENTS_CHANNEL, "device_update")),
            asyncio.create_task(pump(INCIDENT_EVENTS_CHANNEL, "incident_update")),
        ]
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            for task in tasks:
                task.cancel()

    return EventSourceResponse(event_generator())


@router.get("/{device_id}", response_model=DeviceOut)
async def get_device(device_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    device = await session.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "device not found")
    return device


@router.get("/{device_id}/telemetry", response_model=list[TelemetryPointOut])
async def get_device_telemetry(device_id: uuid.UUID, limit: int = 100, session: AsyncSession = Depends(get_db)):
    device = await session.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "device not found")
    result = await session.execute(
        select(TelemetryRow)
        .where(TelemetryRow.device_id == device_id)
        .order_by(TelemetryRow.timestamp.desc())
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/{device_id}/commands", response_model=list[CommandOut])
async def list_device_commands(device_id: uuid.UUID, limit: int = 20, session: AsyncSession = Depends(get_db)):
    device = await session.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "device not found")
    result = await session.execute(
        select(Command).where(Command.device_id == device_id).order_by(Command.requested_at.desc()).limit(limit)
    )
    return result.scalars().all()


@router.post("/{device_id}/commands", response_model=CommandOut, status_code=201)
async def send_command(device_id: uuid.UUID, payload: CommandCreate, session: AsyncSession = Depends(get_db)):
    """Idempotent command execution — see docs/reliability.md Scenario C. A
    repeated idempotency key returns the original command's result and never
    re-executes against the device.
    """
    device = await session.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "device not found")

    idempotency_key = payload.idempotency_key or f"{device_id}:{payload.command_type}:{payload.value}"

    insert_stmt = (
        pg_insert(Command)
        .values(
            id=uuid.uuid4(),
            device_id=device_id,
            command_type=payload.command_type,
            value=payload.value,
            idempotency_key=idempotency_key,
            status="pending",
            requested_at=datetime.now(UTC),
        )
        .on_conflict_do_nothing(index_elements=["idempotency_key"])
        .returning(Command.id)
    )
    result = await session.execute(insert_stmt)
    inserted_id = result.scalar_one_or_none()
    await session.commit()

    if inserted_id is None:
        existing = (
            await session.execute(select(Command).where(Command.idempotency_key == idempotency_key))
        ).scalar_one()
        return existing

    command = (await session.execute(select(Command).where(Command.id == inserted_id))).scalar_one()

    adapter = SimulatedDeviceAdapter(
        device_id=device.external_id,
        device_type=DeviceType(device.device_type),
        fetch_raw=lambda: registry.fetch_raw(device.external_id),
        execute_raw=lambda cmd, val: registry.execute_raw(device.external_id, cmd, val),
    )
    try:
        success = await adapter.execute_command(payload.command_type, payload.value)
        command.status = "done" if success else "failed"
        command.result = "executed" if success else "adapter rejected the command"
    except Exception as exc:
        command.status = "failed"
        command.result = str(exc)

    command.executed_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(command)
    return command


@router.post("/{device_id}/simulate-offline", status_code=202)
async def simulate_offline(device_id: uuid.UUID, fail_mode: str = "auth_error", session: AsyncSession = Depends(get_db)):
    """Demo/testing endpoint: forces a device offline with a specific
    simulated provider failure so the reliability + AI-agent flow can be
    demonstrated on demand. Not part of the production API surface.
    """
    device = await session.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "device not found")
    registry.get_device(device.external_id).go_offline(fail_mode=fail_mode)
    return {"device_id": str(device_id), "external_id": device.external_id, "fail_mode": fail_mode}


@router.post("/{device_id}/simulate-online", status_code=202)
async def simulate_online(device_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    device = await session.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "device not found")
    registry.get_device(device.external_id).go_online()
    return {"device_id": str(device_id), "external_id": device.external_id}
