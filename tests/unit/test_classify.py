from ai_ops_agent import RUNBOOKS, classify_symptom, search_runbook
from shared_schemas import RiskLevel


def test_classifies_auth_error_from_401():
    symptom = classify_symptom(
        {"status": "offline", "last_provider_error": "battery-1: provider API returned HTTP 401"}
    )
    assert symptom == "device_offline_auth_error"


def test_classifies_timeout_from_timed_out_message():
    # The simulated provider raises "...timed out", not the literal word
    # "timeout" — the classifier must catch both phrasings.
    symptom = classify_symptom({"status": "offline", "last_provider_error": "battery-1: provider API timed out"})
    assert symptom == "device_offline_timeout"


def test_classifies_unreachable_as_timeout_family():
    symptom = classify_symptom({"status": "offline", "last_provider_error": "connection unreachable"})
    assert symptom == "device_offline_timeout"


def test_classifies_offline_with_no_error_detail_as_unknown():
    symptom = classify_symptom({"status": "offline", "last_provider_error": None})
    assert symptom == "device_offline_unknown"


def test_classifies_online_device_with_rejected_readings_as_data_quality():
    symptom = classify_symptom({"status": "healthy", "has_rejected_readings": True})
    assert symptom == "data_quality_warning"


def test_classifies_healthy_device_with_no_issues_as_unknown():
    symptom = classify_symptom({"status": "healthy", "has_rejected_readings": False})
    assert symptom == "unknown"


def test_every_runbook_symptom_is_reachable_by_the_classifier():
    reachable_symptoms = {
        classify_symptom({"status": "offline", "last_provider_error": "HTTP 401"}),
        classify_symptom({"status": "offline", "last_provider_error": "timed out"}),
        classify_symptom({"status": "offline", "last_provider_error": ""}),
        classify_symptom({"status": "healthy", "has_rejected_readings": True}),
    }
    assert set(RUNBOOKS.keys()) <= reachable_symptoms


def test_auth_error_runbook_is_level_1_automatic_with_high_confidence():
    runbook = search_runbook("device_offline_auth_error")
    assert runbook.risk_level == RiskLevel.LEVEL_1_AUTOMATIC
    assert runbook.default_confidence >= 0.9


def test_unknown_offline_runbook_is_level_2_approval_required():
    runbook = search_runbook("device_offline_unknown")
    assert runbook.risk_level == RiskLevel.LEVEL_2_APPROVAL_REQUIRED


def test_no_runbook_maps_to_a_level_3_prohibited_action():
    # Level 3 actions must never be reachable through the runbook -> tool
    # path — see docs/ai-safety.md. This is a structural guarantee, not a
    # policy the agent is merely told to follow.
    for runbook in RUNBOOKS.values():
        assert runbook.risk_level != RiskLevel.LEVEL_3_PROHIBITED


def test_unmatched_symptom_returns_no_runbook():
    assert search_runbook("nonexistent_symptom") is None
