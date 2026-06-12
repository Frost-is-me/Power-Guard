import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EventType(str, enum.Enum):
    """Incident categories produced by ML, CV, or rule-based detectors."""

    OUTAGE_PREDICTION = "OUTAGE_PREDICTION"
    THEFT_DETECTION = "THEFT_DETECTION"
    OVERVOLTAGE = "OVERVOLTAGE"
    UNDERVOLTAGE = "UNDERVOLTAGE"
    OVERCURRENT = "OVERCURRENT"
    OVERTEMPERATURE = "OVERTEMPERATURE"
    VISUAL_FAULT = "VISUAL_FAULT"
    MANUAL_RELAY = "MANUAL_RELAY"
    SYSTEM = "SYSTEM"


class Severity(str, enum.Enum):
    """Alert priority for dashboard highlighting and relay automation."""

    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class Telemetry(Base):
    """
    Time-series electrical readings from ACS712 (current), voltage sensing,
    and DS18B20 (temperature) on the Raspberry Pi edge device.
    """

    __tablename__ = "telemetry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    voltage: Mapped[float] = mapped_column(Float, nullable=False)
    current: Mapped[float] = mapped_column(Float, nullable=False)
    temperature: Mapped[float] = mapped_column(Float, nullable=False)


class SystemLog(Base):
    """
    Incident log for AI diagnostics, theft detection, and outage predictions.
    `description_ar` stores Claude-generated Arabic summaries for Iraqi users.
    """

    __tablename__ = "system_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    event_type: Mapped[EventType] = mapped_column(
        Enum(EventType, name="event_type_enum", native_enum=False),
        nullable=False,
        index=True,
    )
    severity: Mapped[Severity] = mapped_column(
        Enum(Severity, name="severity_enum", native_enum=False),
        nullable=False,
        index=True,
    )
    description_ar: Mapped[str] = mapped_column(Text, nullable=False)
    relay_triggered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
