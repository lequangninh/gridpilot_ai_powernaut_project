from datetime import datetime

from pydantic import BaseModel, Field

from shared_schemas.enums import DataQuality, DeviceType


class TelemetryReading(BaseModel):
    """A single normalized metric reading, ready to persist."""

    device_id: str
    metric: str
    value: float
    unit: str
    timestamp: datetime
    quality: DataQuality = DataQuality.GOOD
    rejection_reason: str | None = None


class DeviceTelemetry(BaseModel):
    """The normalized shape every adapter produces, regardless of vendor format."""

    device_id: str
    device_type: DeviceType
    timestamp: datetime
    power_kw: float
    status: str
    metrics: dict[str, float] = Field(default_factory=dict)
    raw: dict = Field(default_factory=dict, exclude=True)
