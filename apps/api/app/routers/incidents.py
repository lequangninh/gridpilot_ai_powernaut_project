import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.models import Incident
from app.schemas import ApproveActionRequest, IncidentDetailOut, IncidentOut
from app.services.agent_runner import approve_incident_action, investigate_incident

router = APIRouter(prefix="/api/v1/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentOut])
async def list_incidents(status: str | None = None, session: AsyncSession = Depends(get_db)):
    query = select(Incident).order_by(Incident.created_at.desc())
    if status is not None:
        query = query.where(Incident.status == status)
    result = await session.execute(query)
    return result.scalars().all()


@router.get("/{incident_id}", response_model=IncidentDetailOut)
async def get_incident(incident_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    result = await session.execute(
        select(Incident).options(selectinload(Incident.actions)).where(Incident.id == incident_id)
    )
    incident = result.scalar_one_or_none()
    if incident is None:
        raise HTTPException(404, "incident not found")
    return incident


@router.post("/{incident_id}/investigate", response_model=IncidentDetailOut)
async def trigger_investigation(incident_id: uuid.UUID, session: AsyncSession = Depends(get_db)):
    incident = await session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(404, "incident not found")
    await investigate_incident(str(incident_id))
    result = await session.execute(
        select(Incident)
        .options(selectinload(Incident.actions))
        .where(Incident.id == incident_id)
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()


@router.post("/{incident_id}/approve-action", response_model=IncidentDetailOut)
async def approve_action(incident_id: uuid.UUID, payload: ApproveActionRequest, session: AsyncSession = Depends(get_db)):
    incident = await session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(404, "incident not found")
    if incident.status != "awaiting_approval":
        raise HTTPException(409, f"incident is not awaiting approval (status={incident.status})")
    if not incident.recommended_action:
        raise HTTPException(409, "incident has no recommended action to approve")

    if payload.approve:
        await approve_incident_action(str(incident_id), payload.approved_by)
    else:
        incident.status = "escalated"
        await session.commit()

    result = await session.execute(
        select(Incident)
        .options(selectinload(Incident.actions))
        .where(Incident.id == incident_id)
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()
