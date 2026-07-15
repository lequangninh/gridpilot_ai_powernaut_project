import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    status: str
    created_at: datetime


class CustomerCreate(BaseModel):
    name: str


class SiteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    customer_id: uuid.UUID
    name: str
    location: str
    timezone: str


class SiteCreate(BaseModel):
    customer_id: uuid.UUID
    name: str
    location: str = ""
    timezone: str = "Europe/Berlin"


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    site_id: uuid.UUID
    provider: str
    device_type: str
    external_id: str
    status: str
    last_seen_at: datetime | None = None


class TelemetryPointOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    timestamp: datetime
    metric: str
    value: float
    quality: str


class CommandCreate(BaseModel):
    command_type: str
    value: float | None = None
    idempotency_key: str | None = None


class CommandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    device_id: uuid.UUID
    command_type: str
    value: float | None
    status: str
    result: str | None
    requested_at: datetime
    executed_at: datetime | None


class OptimizationRunRequest(BaseModel):
    site_id: uuid.UUID
    horizon_hours: int = 24


class ScheduleStepOut(BaseModel):
    hour: int
    timestamp: datetime
    price_eur_per_kwh: float
    battery_power_kw: float  # positive = charging, negative = discharging
    ev_power_kw: float
    grid_power_kw: float
    soc_percent: float


class OptimizationPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    site_id: uuid.UUID
    start_time: datetime
    end_time: datetime
    baseline_cost_eur: float
    optimized_cost_eur: float
    projected_savings_eur: float
    grid_peak_reduction_pct: float
    self_consumption_increase_pct: float
    schedule: list[dict]
    status: str


class AgentActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    tool_name: str
    risk_level: str
    input: dict
    output: dict
    approval_status: str
    approved_by: str | None
    created_at: datetime


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    device_id: uuid.UUID
    severity: str
    status: str
    title: str
    root_cause: str | None
    recommended_action: str | None
    ai_confidence: float | None
    risk_level: str | None
    created_at: datetime
    resolved_at: datetime | None


class IncidentDetailOut(IncidentOut):
    actions: list[AgentActionOut] = Field(default_factory=list)


class ApproveActionRequest(BaseModel):
    approved_by: str = "operator"
    approve: bool = True


class FleetSummaryOut(BaseModel):
    total_devices: int
    healthy: int
    warning: int
    down: int
    solar_generation_kw: float
    battery_discharge_kw: float
    grid_consumption_kw: float
    flexible_capacity_kw: float
