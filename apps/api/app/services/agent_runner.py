from datetime import UTC, datetime

import structlog
from sqlalchemy import select

from ai_ops_agent import AgentTools, build_investigation_graph, execute_approved_action, initial_state
from app.db import async_session_factory
from app.models import AgentAction, Customer, Device, Incident, Site
from app.models import Telemetry as TelemetryRow
from app.registry import registry
from app.services.agent_client import build_llm
from app.services.event_bus import INCIDENT_EVENTS_CHANNEL, publish_event
from device_simulator import ProviderError

logger = structlog.get_logger()


async def _get_device_status(external_id: str) -> dict:
    async with async_session_factory() as session:
        device = (await session.execute(select(Device).where(Device.external_id == external_id))).scalar_one()
        return {
            "status": device.status,
            "last_seen_at": device.last_seen_at.isoformat() if device.last_seen_at else None,
            "last_provider_error": device.last_error,
            "has_rejected_readings": device.has_rejected_readings,
        }


async def _get_recent_telemetry(external_id: str) -> list[dict]:
    async with async_session_factory() as session:
        device = (await session.execute(select(Device).where(Device.external_id == external_id))).scalar_one()
        rows = (
            await session.execute(
                select(TelemetryRow)
                .where(TelemetryRow.device_id == device.id)
                .order_by(TelemetryRow.timestamp.desc())
                .limit(20)
            )
        ).scalars().all()
        return [
            {"metric": r.metric, "value": r.value, "timestamp": r.timestamp.isoformat(), "quality": r.quality}
            for r in rows
        ]


async def _check_provider_api(external_id: str) -> dict:
    try:
        await registry.fetch_raw(external_id)
        return {"reachable": True}
    except ProviderError as exc:
        return {"reachable": False, "error": str(exc)}


async def _get_customer_configuration(external_id: str) -> dict:
    async with async_session_factory() as session:
        device = (await session.execute(select(Device).where(Device.external_id == external_id))).scalar_one()
        site = (await session.execute(select(Site).where(Site.id == device.site_id))).scalar_one()
        customer = (await session.execute(select(Customer).where(Customer.id == site.customer_id))).scalar_one()
        return {"customer_name": customer.name, "site_name": site.name, "timezone": site.timezone}


async def _refresh_authentication(external_id: str) -> bool:
    registry.get_device(external_id).go_online()
    return True


async def _restart_connector(external_id: str) -> bool:
    registry.get_device(external_id).go_online()
    return True


async def _resync_telemetry(external_id: str) -> bool:
    async with async_session_factory() as session:
        device = (await session.execute(select(Device).where(Device.external_id == external_id))).scalar_one()
        device.has_rejected_readings = False
        if device.status == "data_quality_warning":
            device.status = "healthy"
        await session.commit()
    return True


async def _create_incident(external_id: str, title: str, severity: str) -> str:
    async with async_session_factory() as session:
        device = (await session.execute(select(Device).where(Device.external_id == external_id))).scalar_one()
        incident = Incident(device_id=device.id, severity=severity, status="open", title=title)
        session.add(incident)
        await session.commit()
        return str(incident.id)


async def _notify_engineer(incident_id: str, message: str) -> None:
    logger.info("notify_engineer", incident_id=incident_id, message=message)


def build_agent_tools() -> AgentTools:
    return AgentTools(
        get_device_status=_get_device_status,
        get_recent_telemetry=_get_recent_telemetry,
        check_provider_api=_check_provider_api,
        get_customer_configuration=_get_customer_configuration,
        refresh_authentication=_refresh_authentication,
        restart_connector=_restart_connector,
        resync_telemetry=_resync_telemetry,
        create_incident=_create_incident,
        notify_engineer=_notify_engineer,
    )


async def investigate_open_incidents() -> None:
    async with async_session_factory() as session:
        result = await session.execute(select(Incident).where(Incident.status == "open"))
        incident_ids = [row.id for row in result.scalars().all()]

    for incident_id in incident_ids:
        await investigate_incident(str(incident_id))


async def investigate_incident(incident_id: str) -> None:
    async with async_session_factory() as session:
        incident = (await session.execute(select(Incident).where(Incident.id == incident_id))).scalar_one()
        device = (await session.execute(select(Device).where(Device.id == incident.device_id))).scalar_one()
        incident.status = "investigating"
        await session.commit()
        device_external_id = device.external_id

    try:
        tools = build_agent_tools()
        llm = build_llm()
        graph = build_investigation_graph(tools, llm)
        state = await graph.ainvoke(initial_state(incident_id, device_external_id))
    except Exception:
        logger.exception("agent_investigation_failed", incident_id=incident_id)
        async with async_session_factory() as session:
            incident = (await session.execute(select(Incident).where(Incident.id == incident_id))).scalar_one()
            incident.status = "open"  # retry on the next tick; AI is a layer, not a dependency
            await session.commit()
        return

    async with async_session_factory() as session:
        incident = (await session.execute(select(Incident).where(Incident.id == incident_id))).scalar_one()
        incident.root_cause = state["diagnosis"]
        incident.ai_confidence = state["confidence"]
        incident.recommended_action = state.get("recommended_action")
        incident.risk_level = state.get("risk_level")
        incident.status = state["status"]
        if state["status"] == "resolved":
            incident.resolved_at = datetime.now(UTC)

        for call in state["tool_calls"]:
            session.add(
                AgentAction(
                    incident_id=incident.id,
                    tool_name=call["tool_name"],
                    risk_level=call["risk_level"],
                    input=call["input"],
                    output=call["output"],
                    approval_status=call["approval_status"],
                )
            )
        await session.commit()

    await publish_event(INCIDENT_EVENTS_CHANNEL, {"incident_id": incident_id, "status": state["status"]})


async def approve_incident_action(incident_id: str, approved_by: str) -> Incident:
    async with async_session_factory() as session:
        incident = (await session.execute(select(Incident).where(Incident.id == incident_id))).scalar_one()
        device = (await session.execute(select(Device).where(Device.id == incident.device_id))).scalar_one()
        action = incident.recommended_action
        device_external_id = device.external_id

    tools = build_agent_tools()
    success, verified, calls = await execute_approved_action(tools, device_external_id, action, approved_by)

    async with async_session_factory() as session:
        incident = (await session.execute(select(Incident).where(Incident.id == incident_id))).scalar_one()
        incident.status = "resolved" if verified else "escalated"
        if verified:
            incident.resolved_at = datetime.now(UTC)
        for call in calls:
            session.add(
                AgentAction(
                    incident_id=incident.id,
                    tool_name=call["tool_name"],
                    risk_level=call["risk_level"],
                    input=call["input"],
                    output=call["output"],
                    approval_status=call["approval_status"],
                    approved_by=approved_by,
                )
            )
        await session.commit()
        await session.refresh(incident)
        result_incident = incident

    await publish_event(INCIDENT_EVENTS_CHANNEL, {"incident_id": incident_id, "status": result_incident.status})
    return result_incident
