from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class EventType(str, Enum):
    OUTAGE_PREDICTION = "OUTAGE_PREDICTION"
    THEFT_DETECTION = "THEFT_DETECTION"
    OVERVOLTAGE = "OVERVOLTAGE"
    UNDERVOLTAGE = "UNDERVOLTAGE"
    OVERCURRENT = "OVERCURRENT"
    OVERTEMPERATURE = "OVERTEMPERATURE"
    VISUAL_FAULT = "VISUAL_FAULT"
    MANUAL_RELAY = "MANUAL_RELAY"
    SYSTEM = "SYSTEM"


class Severity(str, Enum):
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


# ---------------------------------------------------------------------------
# Telemetry (MQTT ingress + analytics API)
# ---------------------------------------------------------------------------


class TelemetryBase(BaseModel):
    voltage: float = Field(..., description="Line voltage in volts (V)")
    current: float = Field(..., description="Load current in amperes (A)")
    temperature: float = Field(..., description="Ambient/component temperature in °C")


class TelemetryCreate(TelemetryBase):
    """Payload shape published by the Raspberry Pi to `powerguard/sensors`."""

    timestamp: datetime | None = Field(
        default=None,
        description="ISO-8601 reading time; server assigns UTC now if omitted",
    )


class TelemetryRead(TelemetryBase):
    id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class TelemetryMQTTPayload(TelemetryCreate):
    """Alias used by the MQTT subscriber for incoming JSON messages."""


# ---------------------------------------------------------------------------
# System logs (AI diagnostics & incident history)
# ---------------------------------------------------------------------------


class SystemLogBase(BaseModel):
    event_type: EventType
    severity: Severity
    description_ar: str = Field(
        ...,
        min_length=1,
        description="Arabic diagnostic summary from Claude or rule-based fallback",
    )
    relay_triggered: bool = False


class SystemLogCreate(SystemLogBase):
    timestamp: datetime | None = None


class SystemLogRead(SystemLogBase):
    id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Relay control (4-channel module manual override)
# ---------------------------------------------------------------------------


class RelayChannelState(BaseModel):
    channel: int = Field(..., ge=1, le=4, description="Relay channel 1–4")
    state: bool = Field(..., description="True = energized (ON), False = de-energized (OFF)")


class RelayControlRequest(BaseModel):
    """Toggle one or more channels on the 4-channel relay module."""

    channels: list[RelayChannelState] = Field(
        ...,
        min_length=1,
        max_length=4,
        description="Per-channel desired states",
    )


class RelayControlResponse(BaseModel):
    success: bool
    message: str
    channels: list[RelayChannelState]


# ---------------------------------------------------------------------------
# Aggregated system health (dashboard snapshot)
# ---------------------------------------------------------------------------


class SystemHealthResponse(BaseModel):
    status: str = Field(..., description="Overall health: healthy | degraded | critical")
    latest_telemetry: TelemetryRead | None = None
    active_critical_count: int = 0
    active_warning_count: int = 0
    relay_states: dict[int, bool] = Field(
        default_factory=lambda: {1: False, 2: False, 3: False, 4: False},
        description="Last known relay channel states",
    )


# ---------------------------------------------------------------------------
# Chat (SCADA Operator Assistant)
# ---------------------------------------------------------------------------


class ChatMessage(BaseModel):
    role: str = Field(..., description="Message author role: user | assistant | system")
    content: str = Field(..., description="Raw text of the message")


class ChatRequest(BaseModel):
    message: str = Field(..., description="Latest query message from the operator")
    history: list[ChatMessage] = Field(default_factory=list, description="Previous message exchange")


class ChatResponse(BaseModel):
    response: str = Field(..., description="Response content (Markdown formatted)")
    warning: str | None = Field(None, description="Operational warning if running in simulation or degraded state")
    mode: str = Field(..., description="Current running mode: test | real")

