from shared_schemas import DataQuality, DeviceTelemetry, TelemetryReading

# Physical bounds per metric. A value outside these is not "unusual", it's
# impossible (e.g. a battery cannot be at 147% charge) — so it is rejected
# outright rather than clamped, which would silently misrepresent device
# state to the optimizer and the dashboard. See docs/reliability.md Scenario B.
METRIC_BOUNDS: dict[str, tuple[float, float]] = {
    "soc_percent": (0.0, 100.0),
    "ev_soc_percent": (0.0, 100.0),
    "temperature_c": (-25.0, 90.0),
    "flow_temp_c": (0.0, 90.0),
    "target_room_temp_c": (5.0, 30.0),
    "power_kw": (-50.0, 50.0),
    "session_energy_kwh": (0.0, 500.0),
    "import_power_kw": (0.0, 100.0),
    "export_power_kw": (0.0, 100.0),
    "net_power_kw": (-100.0, 100.0),
    "voltage_v": (180.0, 260.0),
}

METRIC_UNITS: dict[str, str] = {
    "soc_percent": "%",
    "ev_soc_percent": "%",
    "temperature_c": "°C",
    "flow_temp_c": "°C",
    "target_room_temp_c": "°C",
    "power_kw": "kW",
    "session_energy_kwh": "kWh",
    "import_power_kw": "kW",
    "export_power_kw": "kW",
    "net_power_kw": "kW",
    "voltage_v": "V",
}


def validate_and_normalize(telemetry: DeviceTelemetry) -> list[TelemetryReading]:
    """Validate every metric in a normalized DeviceTelemetry event and turn it
    into persistable TelemetryReading rows. Out-of-bounds values are marked
    REJECTED (with a reason) rather than dropped silently or clamped, so the
    rejection itself is visible and auditable.
    """
    readings: list[TelemetryReading] = []
    for metric, value in telemetry.metrics.items():
        bounds = METRIC_BOUNDS.get(metric)
        quality = DataQuality.GOOD
        rejection_reason = None
        if bounds is not None and not (bounds[0] <= value <= bounds[1]):
            quality = DataQuality.REJECTED
            rejection_reason = (
                f"{metric}={value} outside physically valid range [{bounds[0]}, {bounds[1]}]"
            )
        readings.append(
            TelemetryReading(
                device_id=telemetry.device_id,
                metric=metric,
                value=value,
                unit=METRIC_UNITS.get(metric, ""),
                timestamp=telemetry.timestamp,
                quality=quality,
                rejection_reason=rejection_reason,
            )
        )
    return readings


def has_rejected_readings(readings: list[TelemetryReading]) -> bool:
    return any(r.quality == DataQuality.REJECTED for r in readings)
