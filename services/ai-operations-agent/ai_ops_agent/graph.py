from datetime import UTC, datetime
from typing import Annotated, TypedDict

from langgraph.graph import END, StateGraph
from shared_schemas import RiskLevel

from ai_ops_agent.classify import classify_symptom
from ai_ops_agent.runbooks import Runbook, search_runbook
from ai_ops_agent.tools import AgentTools

CONFIDENCE_AUTO_EXECUTE_THRESHOLD = 0.7


def _append(existing: list, new: list) -> list:
    return existing + new


class ToolCallRecord(TypedDict):
    tool_name: str
    risk_level: str
    input: dict
    output: dict
    approval_status: str


class AgentState(TypedDict):
    incident_id: str
    device_id: str
    symptom: str
    device_status: dict
    recent_telemetry: list
    provider_status: dict
    customer_config: dict
    runbook: Runbook | None
    diagnosis: str
    confidence: float
    llm_available: bool
    recommended_action: str | None
    risk_level: str | None
    action_executed: bool
    verified: bool
    status: str  # investigating | resolved | awaiting_approval | escalated
    tool_calls: Annotated[list[ToolCallRecord], _append]


def build_investigation_graph(tools: AgentTools, llm=None):
    """Builds the LangGraph state machine described in docs/architecture.md:

        detect -> gather -> classify -> read runbook -> diagnose
            -> risk gate -> execute (Level 1) | human review (Level 2) -> verify -> resolve

    ``llm`` is an optional chat model used only to phrase the diagnosis in
    natural language from the runbook + gathered context. If it's None or
    raises, the graph falls back to the runbook's rule-based diagnosis
    verbatim — the workflow (and the risk decision) never depends on the LLM
    succeeding. See docs/reliability.md Scenario D.
    """

    async def classify_problem(state: AgentState) -> dict:
        symptom = classify_symptom(state["device_status"])
        return {"symptom": symptom}

    async def gather_device_data(state: AgentState) -> dict:
        device_id = state["device_id"]
        device_status = await tools.get_device_status(device_id)
        telemetry = await tools.get_recent_telemetry(device_id)
        provider_status = await tools.check_provider_api(device_id)
        customer_config = await tools.get_customer_configuration(device_id)
        calls = [
            ToolCallRecord(
                tool_name=name,
                risk_level=RiskLevel.LEVEL_1_AUTOMATIC,
                input={"device_id": device_id},
                output=output,
                approval_status="not_required",
            )
            for name, output in [
                ("get_device_status", device_status),
                ("get_recent_telemetry", {"count": len(telemetry)}),
                ("check_provider_api", provider_status),
                ("get_customer_configuration", customer_config),
            ]
        ]
        return {
            "device_status": device_status,
            "recent_telemetry": telemetry,
            "provider_status": provider_status,
            "customer_config": customer_config,
            "tool_calls": calls,
        }

    async def read_runbook(state: AgentState) -> dict:
        runbook = search_runbook(state["symptom"])
        call = ToolCallRecord(
            tool_name="search_runbook",
            risk_level=RiskLevel.LEVEL_1_AUTOMATIC,
            input={"symptom": state["symptom"]},
            output={"runbook_id": runbook.id if runbook else None},
            approval_status="not_required",
        )
        return {"runbook": runbook, "tool_calls": [call]}

    async def diagnose(state: AgentState) -> dict:
        runbook = state.get("runbook")
        if runbook is None:
            return {
                "diagnosis": "No matching runbook found for this symptom.",
                "confidence": 0.2,
                "recommended_action": None,
                "risk_level": None,
                "llm_available": llm is not None,
            }

        diagnosis_text = runbook.diagnosis_template
        confidence = runbook.default_confidence
        llm_available = True

        if llm is not None:
            try:
                prompt = (
                    "You are GridPilot AI's operations assistant. A device incident is "
                    f"being investigated.\n\nSymptom classification: {state['symptom']}\n"
                    f"Runbook guidance: {runbook.diagnosis_template}\n"
                    f"Device status: {state['device_status']}\n"
                    f"Provider API status: {state['provider_status']}\n\n"
                    "In 2-3 sentences, state the most likely root cause. Be concrete and "
                    "reference the specific evidence (error codes, timing) you were given."
                )
                response = await llm.ainvoke(prompt)
                diagnosis_text = getattr(response, "content", str(response)) or diagnosis_text
            except Exception:
                llm_available = False
                # Fall back to the runbook's rule-based diagnosis verbatim.
        else:
            llm_available = False

        return {
            "diagnosis": diagnosis_text,
            "confidence": confidence,
            "recommended_action": runbook.recommended_action,
            "risk_level": runbook.risk_level,
            "llm_available": llm_available,
        }

    def route_after_diagnosis(state: AgentState) -> str:
        if state.get("risk_level") == RiskLevel.LEVEL_1_AUTOMATIC and state["confidence"] >= (
            CONFIDENCE_AUTO_EXECUTE_THRESHOLD
        ):
            return "execute_automatic"
        return "human_review"

    async def execute_automatic(state: AgentState) -> dict:
        action = state["recommended_action"]
        executor = tools.executor_for(action)
        success = await executor(state["device_id"])
        call = ToolCallRecord(
            tool_name=action,
            risk_level=RiskLevel.LEVEL_1_AUTOMATIC,
            input={"device_id": state["device_id"]},
            output={"success": success},
            approval_status="not_required",
        )
        return {"action_executed": success, "tool_calls": [call]}

    async def verify_fix(state: AgentState) -> dict:
        # Check connectivity directly rather than the device's DB status —
        # that field only updates on the next successful ingestion tick, so
        # reading it here would report "still broken" even immediately after
        # a successful fix.
        provider_status = await tools.check_provider_api(state["device_id"])
        verified = bool(provider_status.get("reachable"))
        return {
            "verified": verified,
            "status": "resolved" if verified else "escalated",
            "provider_status": provider_status,
        }

    async def human_review(state: AgentState) -> dict:
        await tools.notify_engineer(
            state["incident_id"], f"AI proposes '{state['recommended_action']}' — approval required"
        )
        call = ToolCallRecord(
            tool_name="notify_engineer",
            risk_level=state.get("risk_level") or RiskLevel.LEVEL_2_APPROVAL_REQUIRED,
            input={"incident_id": state["incident_id"]},
            output={},
            approval_status="pending",
        )
        return {"status": "awaiting_approval", "tool_calls": [call]}

    graph = StateGraph(AgentState)
    graph.add_node("classify_problem", classify_problem)
    graph.add_node("gather_device_data", gather_device_data)
    graph.add_node("read_runbook", read_runbook)
    graph.add_node("diagnose", diagnose)
    graph.add_node("execute_automatic", execute_automatic)
    graph.add_node("verify_fix", verify_fix)
    graph.add_node("human_review", human_review)

    # Data must be gathered before it can be classified — classify_problem
    # inspects device_status, which only gather_device_data populates.
    graph.set_entry_point("gather_device_data")
    graph.add_edge("gather_device_data", "classify_problem")
    graph.add_edge("classify_problem", "read_runbook")
    graph.add_edge("read_runbook", "diagnose")
    graph.add_conditional_edges(
        "diagnose",
        route_after_diagnosis,
        {"execute_automatic": "execute_automatic", "human_review": "human_review"},
    )
    graph.add_edge("execute_automatic", "verify_fix")
    graph.add_edge("verify_fix", END)
    graph.add_edge("human_review", END)

    return graph.compile()


def initial_state(incident_id: str, device_id: str) -> AgentState:
    return AgentState(
        incident_id=incident_id,
        device_id=device_id,
        symptom="",
        device_status={},
        recent_telemetry=[],
        provider_status={},
        customer_config={},
        runbook=None,
        diagnosis="",
        confidence=0.0,
        llm_available=False,
        recommended_action=None,
        risk_level=None,
        action_executed=False,
        verified=False,
        status="investigating",
        tool_calls=[],
    )
