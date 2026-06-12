"""
AI service stubs for Phase 1.

Production replacements:
  - TensorFlow Lite  : on-device outage forecasting from telemetry windows
  - YOLOv8           : Raspberry Pi Camera Module V2 visual fault detection
  - Claude 3 Haiku   : Arabic diagnostic summaries via Anthropic API
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from app.config import settings
from app.schemas import EventType, Severity

logger = logging.getLogger("powerguard.ai")

# Iraqi residential grid reference thresholds (Phase 1 rule-based fallbacks)
VOLTAGE_NOMINAL = 230.0
VOLTAGE_WARNING_LOW = 200.0
VOLTAGE_CRITICAL_LOW = 180.0
VOLTAGE_WARNING_HIGH = 250.0
VOLTAGE_CRITICAL_HIGH = 270.0
CURRENT_WARNING = 25.0
CURRENT_CRITICAL = 28.0
TEMP_WARNING = 45.0
TEMP_CRITICAL = 55.0


class AIService:
    """Placeholder AI pipeline — swap internals without changing call sites."""

    @staticmethod
    def forecast_outage(
        readings: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        TensorFlow Lite stub: predict outage probability from recent telemetry.

        Returns placeholder forecast data until the TFLite model is deployed
        on the Raspberry Pi 4.
        """
        if len(readings) < 5:
            return {
                "model": "tflite_outage_forecast_v0_stub",
                "outage_probability": 0.05,
                "minutes_until_outage": None,
                "confidence": 0.0,
                "trend": "insufficient_data",
            }

        voltages = [r["voltage"] for r in readings[-20:]]
        avg_v = sum(voltages) / len(voltages)
        slope = voltages[-1] - voltages[0]

        probability = 0.12
        minutes_until: int | None = None
        trend = "stable"

        if avg_v < VOLTAGE_WARNING_LOW:
            probability = 0.65
            minutes_until = 12
            trend = "declining_voltage"
        elif slope < -3.0:
            probability = 0.45
            minutes_until = 15
            trend = "rapid_voltage_drop"

        return {
            "model": "tflite_outage_forecast_v0_stub",
            "outage_probability": round(probability, 3),
            "minutes_until_outage": minutes_until,
            "confidence": 0.72,
            "trend": trend,
            "avg_voltage": round(avg_v, 2),
        }

    @staticmethod
    def detect_visual_fault(image_path: str | None = None) -> dict[str, Any]:
        """
        YOLOv8 stub: detect burnt wires, overheating, or meter tampering.

        `image_path` will point to a frame captured by Camera Module V2 in production.
        """
        return {
            "model": "yolov8n_powerguard_stub",
            "image_path": image_path,
            "detections": [],
            "fault_detected": False,
            "labels": [],
            "confidence": 0.0,
            "message": "YOLOv8 stub — no visual faults simulated in Phase 1",
        }

    @staticmethod
    async def generate_arabic_diagnostic(
        event_type: EventType,
        severity: Severity,
        context: dict[str, Any],
    ) -> str:
        """
        Claude 3 Haiku stub: produce Arabic explanation of what/why/next steps.

        When ANTHROPIC_API_KEY is configured, this can be wired to the real API.
        """
        if settings.ANTHROPIC_API_KEY and settings.ANTHROPIC_API_KEY != "your-api-key-here":
            logger.info("Claude API key present — stub would call Anthropic here")
            # Production: httpx POST to https://api.anthropic.com/v1/messages

        voltage = context.get("voltage", "—")
        current = context.get("current", "—")
        temperature = context.get("temperature", "—")

        templates: dict[tuple[EventType, Severity], str] = {
            (EventType.OUTAGE_PREDICTION, Severity.WARNING): (
                f"تحذير: احتمال انقطاع التيار خلال {context.get('minutes_until_outage', 15)} دقيقة. "
                f"الجهد الحالي {voltage}V منخفض عن المعدل الطبيعي. "
                "يُنصح بتفعيل مصدر الطاقة الاحتياطي."
            ),
            (EventType.OUTAGE_PREDICTION, Severity.CRITICAL): (
                f"حرج: انقطاع التيار وشيك! الجهد {voltage}V. "
                "تم تفعيل المرحّل تلقائياً للتحويل إلى الطاقة الاحتياطية."
            ),
            (EventType.THEFT_DETECTION, Severity.WARNING): (
                f"تنبيه: قراءة تيار غير طبيعية ({current}A) قد تشير إلى سرقة كهرباء. "
                "يُرجى فحص التوصيلات غير المصرّح بها."
            ),
            (EventType.OVERVOLTAGE, Severity.CRITICAL): (
                f"جهد زائد خطير: {voltage}V. تم فصل الحمل عبر المرحّل لحماية الأجهزة."
            ),
            (EventType.UNDERVOLTAGE, Severity.WARNING): (
                f"انخفاض في الجهد: {voltage}V. قد يؤثر على عمل الأجهزة الكهربائية."
            ),
            (EventType.OVERCURRENT, Severity.CRITICAL): (
                f"تيار زائد: {current}A. خطر على الكابلات — تم تفعيل الحماية."
            ),
            (EventType.OVERTEMPERATURE, Severity.CRITICAL): (
                f"درجة حرارة مرتفعة: {temperature}°C. خطر اشتعال — تم تفعيل المرحّل."
            ),
            (EventType.MANUAL_RELAY, Severity.WARNING): (
                f"تم تغيير حالة المرحّل يدوياً: {context.get('channels', '')}."
            ),
        }

        return templates.get(
            (event_type, severity),
            f"حدث {event_type.value}: الجهد {voltage}V، التيار {current}A، "
            f"الحرارة {temperature}°C. راجع لوحة التحكم للتفاصيل.",
        )

    @staticmethod
    def evaluate_telemetry(
        voltage: float,
        current: float,
        temperature: float,
        outage_forecast: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """
        Rule-based Phase 1 detector. Returns incident dicts when thresholds
        are breached or the ML stub predicts an imminent outage.
        """
        incidents: list[dict[str, Any]] = []

        if voltage >= VOLTAGE_CRITICAL_HIGH:
            incidents.append(
                {
                    "event_type": EventType.OVERVOLTAGE,
                    "severity": Severity.CRITICAL,
                    "relay_triggered": True,
                }
            )
        elif voltage <= VOLTAGE_CRITICAL_LOW:
            incidents.append(
                {
                    "event_type": EventType.UNDERVOLTAGE,
                    "severity": Severity.CRITICAL,
                    "relay_triggered": True,
                }
            )
        elif voltage >= VOLTAGE_WARNING_HIGH or voltage <= VOLTAGE_WARNING_LOW:
            incidents.append(
                {
                    "event_type": (
                        EventType.UNDERVOLTAGE
                        if voltage < VOLTAGE_NOMINAL
                        else EventType.OVERVOLTAGE
                    ),
                    "severity": Severity.WARNING,
                    "relay_triggered": False,
                }
            )

        if current >= CURRENT_CRITICAL:
            incidents.append(
                {
                    "event_type": EventType.OVERCURRENT,
                    "severity": Severity.CRITICAL,
                    "relay_triggered": True,
                }
            )
        elif current >= CURRENT_WARNING:
            incidents.append(
                {
                    "event_type": EventType.THEFT_DETECTION,
                    "severity": Severity.WARNING,
                    "relay_triggered": False,
                }
            )

        if temperature >= TEMP_CRITICAL:
            incidents.append(
                {
                    "event_type": EventType.OVERTEMPERATURE,
                    "severity": Severity.CRITICAL,
                    "relay_triggered": True,
                }
            )
        elif temperature >= TEMP_WARNING:
            incidents.append(
                {
                    "event_type": EventType.OVERTEMPERATURE,
                    "severity": Severity.WARNING,
                    "relay_triggered": False,
                }
            )

        prob = outage_forecast.get("outage_probability", 0.0)
        minutes = outage_forecast.get("minutes_until_outage")
        if prob >= 0.4 and minutes is not None:
            incidents.append(
                {
                    "event_type": EventType.OUTAGE_PREDICTION,
                    "severity": Severity.CRITICAL if prob >= 0.6 else Severity.WARNING,
                    "relay_triggered": prob >= 0.6,
                }
            )

        return incidents

    @staticmethod
    def build_forecast_chart(readings: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """24-hour load forecast stub for Recharts on the React dashboard."""
        now = datetime.now(timezone.utc)
        base_voltage = readings[-1]["voltage"] if readings else VOLTAGE_NOMINAL

        forecast: list[dict[str, Any]] = []
        for hour in range(24):
            ts = now + timedelta(hours=hour)
            # Simulated diurnal pattern — peaks during Iraqi summer afternoon
            factor = 0.92 + 0.08 * abs((hour - 14) / 14)
            forecast.append(
                {
                    "timestamp": ts.isoformat(),
                    "predicted_voltage": round(base_voltage * factor, 2),
                    "outage_risk": round(max(0.05, 0.6 - factor * 0.5), 3),
                }
            )
        return forecast


ai_service = AIService()
