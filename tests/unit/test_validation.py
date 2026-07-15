from datetime import UTC, datetime

from shared_schemas import DataQuality, DeviceTelemetry, DeviceType
from telemetry_pipeline import has_rejected_readings, validate_and_normalize


def _telemetry(metrics: dict) -> DeviceTelemetry:
    return DeviceTelemetry(
        device_id="site-01-battery",
        device_type=DeviceType.BATTERY,
        timestamp=datetime.now(UTC),
        power_kw=2.0,
        status="ok",
        metrics=metrics,
    )


def test_good_reading_passes_validation():
    readings = validate_and_normalize(_telemetry({"soc_percent": 67.0}))
    assert readings[0].quality == DataQuality.GOOD
    assert readings[0].rejection_reason is None


def test_soc_over_100_percent_is_rejected():
    """docs/reliability.md Scenario B: a battery cannot be at 147% charge."""
    readings = validate_and_normalize(_telemetry({"soc_percent": 147.0}))
    assert readings[0].quality == DataQuality.REJECTED
    assert readings[0].rejection_reason is not None
    assert "147" in readings[0].rejection_reason


def test_negative_soc_is_rejected():
    readings = validate_and_normalize(_telemetry({"soc_percent": -5.0}))
    assert readings[0].quality == DataQuality.REJECTED


def test_rejected_value_does_not_poison_other_metrics_in_the_same_event():
    telemetry = _telemetry({"soc_percent": 147.0, "temperature_c": 29.1})
    readings = validate_and_normalize(telemetry)
    by_metric = {r.metric: r for r in readings}
    assert by_metric["soc_percent"].quality == DataQuality.REJECTED
    assert by_metric["temperature_c"].quality == DataQuality.GOOD


def test_has_rejected_readings_flags_the_batch():
    good = validate_and_normalize(_telemetry({"soc_percent": 50.0}))
    bad = validate_and_normalize(_telemetry({"soc_percent": 200.0}))
    assert has_rejected_readings(good) is False
    assert has_rejected_readings(bad) is True


def test_unbounded_metric_is_not_rejected():
    # A metric with no configured bound (e.g. an unrecognized field) should
    # pass through as good rather than being rejected by default — only
    # explicitly bounded metrics are validated.
    readings = validate_and_normalize(_telemetry({"some_future_metric": 999999.0}))
    assert readings[0].quality == DataQuality.GOOD
