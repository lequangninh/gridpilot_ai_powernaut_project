from dataclasses import dataclass

from shared_schemas import RiskLevel


@dataclass(frozen=True)
class Runbook:
    id: str
    symptom: str
    diagnosis_template: str
    recommended_action: str  # tool name to execute
    risk_level: RiskLevel
    default_confidence: float


# Consulted by the AI agent before it proposes a diagnosis — this is the
# knowledge base a real operations team would maintain, not something the
# LLM invents on the fly. See docs/ai-safety.md.
RUNBOOKS: dict[str, Runbook] = {
    "device_offline_auth_error": Runbook(
        id="RB-001",
        symptom="Device stopped reporting telemetry and the provider API returns HTTP 401",
        diagnosis_template=(
            "Device was previously reporting normally. Other devices at the same site "
            "remain online, so a network-wide failure is unlikely. The last provider API "
            "request returned HTTP 401. Most probable cause: expired API credentials."
        ),
        recommended_action="refresh_authentication",
        risk_level=RiskLevel.LEVEL_1_AUTOMATIC,
        default_confidence=0.94,
    ),
    "device_offline_timeout": Runbook(
        id="RB-002",
        symptom="Device stopped reporting telemetry and the provider API times out",
        diagnosis_template=(
            "Device was previously reporting normally, but the provider API is not "
            "responding at all (timeout, not an auth error). This is consistent with a "
            "dropped connector session rather than expired credentials."
        ),
        recommended_action="restart_connector",
        risk_level=RiskLevel.LEVEL_2_APPROVAL_REQUIRED,
        default_confidence=0.75,
    ),
    "device_offline_unknown": Runbook(
        id="RB-003",
        symptom="Device stopped reporting telemetry with no clear provider API error",
        diagnosis_template=(
            "Device has not reported telemetry within its expected interval, but the "
            "provider API is not returning a diagnostic error. Root cause is unclear; "
            "a connector restart is the standard first remediation step."
        ),
        recommended_action="restart_connector",
        risk_level=RiskLevel.LEVEL_2_APPROVAL_REQUIRED,
        default_confidence=0.55,
    ),
    "data_quality_warning": Runbook(
        id="RB-004",
        symptom="Device is reporting telemetry but recent values were rejected as physically invalid",
        diagnosis_template=(
            "The device is online and communicating, but recent readings fell outside "
            "physically valid bounds. This pattern typically clears after a telemetry "
            "re-synchronization rather than indicating a connectivity problem."
        ),
        recommended_action="resync_telemetry",
        risk_level=RiskLevel.LEVEL_1_AUTOMATIC,
        default_confidence=0.85,
    ),
}


def search_runbook(symptom: str) -> Runbook | None:
    return RUNBOOKS.get(symptom)
