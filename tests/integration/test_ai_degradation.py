from ai_ops_agent import AgentTools, build_investigation_graph, initial_state


def _stub_tools(device_status: dict, provider_reachable: bool = True) -> AgentTools:
    async def get_device_status(device_id):
        return device_status

    async def get_recent_telemetry(device_id):
        return []

    async def check_provider_api(device_id):
        return {"reachable": provider_reachable}

    async def get_customer_configuration(device_id):
        return {"customer_name": "Test Co"}

    async def refresh_authentication(device_id):
        return True

    async def restart_connector(device_id):
        return True

    async def resync_telemetry(device_id):
        return True

    async def create_incident(device_id, title, severity):
        return "incident-id"

    async def notify_engineer(incident_id, message):
        return None

    return AgentTools(
        get_device_status=get_device_status,
        get_recent_telemetry=get_recent_telemetry,
        check_provider_api=check_provider_api,
        get_customer_configuration=get_customer_configuration,
        refresh_authentication=refresh_authentication,
        restart_connector=restart_connector,
        resync_telemetry=resync_telemetry,
        create_incident=create_incident,
        notify_engineer=notify_engineer,
    )


class _RaisingLLM:
    async def ainvoke(self, prompt):
        raise RuntimeError("LLM API unavailable")


AUTH_ERROR_STATUS = {"status": "offline", "last_provider_error": "HTTP 401", "has_rejected_readings": False}


async def test_diagnosis_falls_back_to_runbook_text_when_llm_is_none():
    """docs/reliability.md Scenario D: no LLM configured at all."""
    tools = _stub_tools(AUTH_ERROR_STATUS, provider_reachable=True)
    graph = build_investigation_graph(tools, llm=None)

    state = await graph.ainvoke(initial_state("inc-1", "dev-1"))

    assert state["llm_available"] is False
    assert "expired API credentials" in state["diagnosis"]
    assert state["confidence"] == 0.94


async def test_diagnosis_falls_back_when_llm_raises():
    """docs/reliability.md Scenario D: LLM configured but unreachable/erroring."""
    tools = _stub_tools(AUTH_ERROR_STATUS, provider_reachable=True)
    graph = build_investigation_graph(tools, llm=_RaisingLLM())

    state = await graph.ainvoke(initial_state("inc-1", "dev-1"))

    assert state["llm_available"] is False
    assert state["diagnosis"]  # rule-based diagnosis still produced


async def test_incident_pipeline_still_resolves_when_ai_is_down():
    """The critical path (classify -> risk gate -> execute -> verify) must
    not depend on the LLM succeeding — telemetry/rules/alerts stay
    operational per docs/reliability.md Scenario D."""
    tools = _stub_tools(AUTH_ERROR_STATUS, provider_reachable=True)
    graph = build_investigation_graph(tools, llm=_RaisingLLM())

    state = await graph.ainvoke(initial_state("inc-1", "dev-1"))

    assert state["status"] == "resolved"
    assert len(state["tool_calls"]) > 0


async def test_level_1_high_confidence_diagnosis_auto_executes():
    tools = _stub_tools(AUTH_ERROR_STATUS, provider_reachable=True)
    graph = build_investigation_graph(tools, llm=None)

    state = await graph.ainvoke(initial_state("inc-1", "dev-1"))

    assert state["risk_level"] == "level_1_automatic"
    assert state["recommended_action"] == "refresh_authentication"
    assert state["status"] == "resolved"


async def test_level_2_incident_awaits_approval_without_executing():
    unclear_status = {"status": "offline", "last_provider_error": None, "has_rejected_readings": False}
    tools = _stub_tools(unclear_status, provider_reachable=False)
    graph = build_investigation_graph(tools, llm=None)

    state = await graph.ainvoke(initial_state("inc-1", "dev-1"))

    assert state["status"] == "awaiting_approval"
    assert state["risk_level"] == "level_2_approval_required"
    assert state["action_executed"] is False


async def test_verification_escalates_when_provider_is_still_unreachable():
    tools = _stub_tools(AUTH_ERROR_STATUS, provider_reachable=False)
    graph = build_investigation_graph(tools, llm=None)

    state = await graph.ainvoke(initial_state("inc-1", "dev-1"))

    # Level 1 action executes, but if connectivity still fails on verify,
    # the incident escalates rather than being falsely marked resolved.
    assert state["status"] == "escalated"
