from shared_schemas import RiskLevel

from ai_ops_agent.graph import ToolCallRecord
from ai_ops_agent.tools import AgentTools


async def execute_approved_action(
    tools: AgentTools, device_id: str, action: str, approved_by: str
) -> tuple[bool, bool, list[ToolCallRecord]]:
    """Runs a Level-2 action after a human has approved it, then verifies the
    device recovered. Mirrors the automatic path in graph.py's
    execute_automatic/verify_fix nodes, but only ever runs after
    ``approved_by`` is set — never called by the agent on its own.
    """
    executor = tools.executor_for(action)
    success = await executor(device_id)
    action_call = ToolCallRecord(
        tool_name=action,
        risk_level=RiskLevel.LEVEL_2_APPROVAL_REQUIRED,
        input={"device_id": device_id},
        output={"success": success},
        approval_status="approved",
    )

    # Check connectivity directly rather than the device's DB status, which
    # only updates on the next successful ingestion tick — see graph.py's
    # verify_fix for the same reasoning.
    provider_status = await tools.check_provider_api(device_id)
    verified = bool(provider_status.get("reachable"))

    return success, verified, [action_call]
