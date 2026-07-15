from enum import StrEnum


class DeviceType(StrEnum):
    SOLAR = "solar"
    BATTERY = "battery"
    EV_CHARGER = "ev_charger"
    HEAT_PUMP = "heat_pump"
    METER = "meter"


class DeviceStatus(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    OFFLINE = "offline"
    DATA_QUALITY_WARNING = "data_quality_warning"


class DataQuality(StrEnum):
    GOOD = "good"
    WARNING = "warning"
    REJECTED = "rejected"


class CommandType(StrEnum):
    START_CHARGING = "start_charging"
    STOP_CHARGING = "stop_charging"
    START_DISCHARGING = "start_discharging"
    STOP_DISCHARGING = "stop_discharging"
    SET_POWER_TARGET = "set_power_target"
    REFRESH_AUTHENTICATION = "refresh_authentication"
    RESTART_CONNECTOR = "restart_connector"


class CommandStatus(StrEnum):
    PENDING = "pending"
    EXECUTING = "executing"
    DONE = "done"
    FAILED = "failed"
    DUPLICATE_IGNORED = "duplicate_ignored"


class IncidentSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(StrEnum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    AWAITING_APPROVAL = "awaiting_approval"
    RESOLVED = "resolved"
    ESCALATED = "escalated"


class RiskLevel(StrEnum):
    LEVEL_1_AUTOMATIC = "level_1_automatic"
    LEVEL_2_APPROVAL_REQUIRED = "level_2_approval_required"
    LEVEL_3_PROHIBITED = "level_3_prohibited"


class ActionApprovalStatus(StrEnum):
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
