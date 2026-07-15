from dataclasses import dataclass
from typing import Awaitable, Callable

# Every callable here is injected by the host application (apps/api), which
# binds them to the real database / device registry. The agent package itself
# has no database dependency — it only knows the tool contracts. This keeps
# the agent testable in isolation and makes the "what can the agent actually
# do" surface explicit and auditable in one place.
GetDeviceStatus = Callable[[str], Awaitable[dict]]
GetRecentTelemetry = Callable[[str], Awaitable[list[dict]]]
CheckProviderApi = Callable[[str], Awaitable[dict]]
GetCustomerConfiguration = Callable[[str], Awaitable[dict]]
RefreshAuthentication = Callable[[str], Awaitable[bool]]
RestartConnector = Callable[[str], Awaitable[bool]]
ResyncTelemetry = Callable[[str], Awaitable[bool]]
CreateIncident = Callable[[str, str, str], Awaitable[str]]
NotifyEngineer = Callable[[str, str], Awaitable[None]]


@dataclass
class AgentTools:
    """The agent's complete action surface. Read-only tools are unrestricted;
    the three tools that change platform/device behavior
    (refresh_authentication, restart_connector, resync_telemetry) are the
    only ones risk-gated by services.graph.risk_gate. There is no code path
    from this object to anything classified Level 3 in docs/ai-safety.md —
    those actions simply have no tool here.
    """

    get_device_status: GetDeviceStatus
    get_recent_telemetry: GetRecentTelemetry
    check_provider_api: CheckProviderApi
    get_customer_configuration: GetCustomerConfiguration
    refresh_authentication: RefreshAuthentication
    restart_connector: RestartConnector
    resync_telemetry: ResyncTelemetry
    create_incident: CreateIncident
    notify_engineer: NotifyEngineer

    # tool_name -> risk-gated executor, used by the graph's execute node so
    # adding a new Level-1/2 action means adding one entry here.
    def executor_for(self, tool_name: str) -> Callable[[str], Awaitable[bool]]:
        return {
            "refresh_authentication": self.refresh_authentication,
            "restart_connector": self.restart_connector,
            "resync_telemetry": self.resync_telemetry,
        }[tool_name]
