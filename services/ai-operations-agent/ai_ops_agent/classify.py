def classify_symptom(device_status: dict) -> str:
    """Rule-based first pass at classifying an incident from observed device
    state. This runs before (and independently of) any LLM call, so incident
    classification never depends on the LLM being available.
    """
    last_error = (device_status.get("last_provider_error") or "").lower()
    has_rejected_readings = bool(device_status.get("has_rejected_readings"))
    is_offline = device_status.get("status") in ("offline", "degraded")

    if is_offline and "401" in last_error:
        return "device_offline_auth_error"
    if is_offline and ("timeout" in last_error or "timed out" in last_error or "unreachable" in last_error):
        return "device_offline_timeout"
    if is_offline:
        return "device_offline_unknown"
    if has_rejected_readings:
        return "data_quality_warning"
    return "unknown"
