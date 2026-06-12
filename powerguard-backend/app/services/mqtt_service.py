"""
Asynchronous-friendly MQTT client for Mosquitto (paho-mqtt v2.1).

The paho client runs its network loop in a background thread; incoming messages
are dispatched onto the FastAPI asyncio event loop for non-blocking DB and
Socket.IO work.
"""

from __future__ import annotations

import asyncio
import json
import logging
import threading
from typing import Any

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from app.config import settings
from app.database import AsyncSessionLocal
from app import crud
from app.schemas import RelayChannelState, SystemLogCreate, TelemetryCreate
from app.services.ai_service import ai_service
from app.services import socket_service

logger = logging.getLogger("powerguard.mqtt")

_client: mqtt.Client | None = None
_loop: asyncio.AbstractEventLoop | None = None
_connected = threading.Event()

# In-memory mirror of 4-channel relay states (channel -> ON/OFF)
relay_states: dict[int, bool] = {1: False, 2: False, 3: False, 4: False}


def _on_connect(
    client: mqtt.Client,
    userdata: Any,
    connect_flags: Any,
    reason_code: mqtt.ReasonCode,
    properties: Any = None,
) -> None:
    if reason_code.is_failure:
        logger.error("MQTT connect failed: %s", reason_code)
        return

    logger.info("MQTT connected to %s:%s", settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT)
    client.subscribe(settings.MQTT_TELEMETRY_TOPIC, qos=1)
    logger.info("Subscribed to topic: %s", settings.MQTT_TELEMETRY_TOPIC)
    _connected.set()


def _on_disconnect(
    client: mqtt.Client,
    userdata: Any,
    disconnect_flags: Any,
    reason_code: mqtt.ReasonCode,
    properties: Any = None,
) -> None:
    _connected.clear()
    logger.warning("MQTT disconnected: %s", reason_code)


def _on_message(
    client: mqtt.Client,
    userdata: Any,
    message: mqtt.MQTTMessage,
) -> None:
    if _loop is None or not _loop.is_running():
        logger.error("Event loop not ready — dropping MQTT message")
        return

    try:
        payload = json.loads(message.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        logger.error("Invalid MQTT JSON on %s: %s", message.topic, exc)
        return

    asyncio.run_coroutine_threadsafe(_handle_telemetry(payload), _loop)


async def _handle_telemetry(raw: dict[str, Any]) -> None:
    try:
        telemetry_in = TelemetryCreate.model_validate(raw)
    except ValidationError as exc:
        logger.error("Telemetry validation failed: %s", exc)
        return

    async with AsyncSessionLocal() as db:
        record = await crud.create_telemetry(db, telemetry_in)

        socket_payload = {
            "id": record.id,
            "timestamp": record.timestamp.isoformat(),
            "voltage": record.voltage,
            "current": record.current,
            "temperature": record.temperature,
        }
        await socket_service.emit_live_telemetry(socket_payload)

        history = await crud.get_telemetry_for_ai(db, limit=60)
        history_dicts = [
            {
                "voltage": r.voltage,
                "current": r.current,
                "temperature": r.temperature,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in history
        ]

        forecast = ai_service.forecast_outage(history_dicts)
        incidents = ai_service.evaluate_telemetry(
            record.voltage,
            record.current,
            record.temperature,
            forecast,
        )

        for incident in incidents:
            ctx = {
                "voltage": record.voltage,
                "current": record.current,
                "temperature": record.temperature,
                "minutes_until_outage": forecast.get("minutes_until_outage"),
            }
            description_ar = await ai_service.generate_arabic_diagnostic(
                incident["event_type"],
                incident["severity"],
                ctx,
            )
            log = await crud.create_system_log(
                db,
                SystemLogCreate(
                    event_type=incident["event_type"],
                    severity=incident["severity"],
                    description_ar=description_ar,
                    relay_triggered=incident["relay_triggered"],
                ),
            )

            await socket_service.emit_system_alert(
                {
                    "id": log.id,
                    "timestamp": log.timestamp.isoformat(),
                    "event_type": log.event_type.value,
                    "severity": log.severity.value,
                    "description_ar": log.description_ar,
                    "relay_triggered": log.relay_triggered,
                }
            )

            if log.relay_triggered:
                await _auto_trigger_backup_relay()


async def _auto_trigger_backup_relay() -> None:
    """Channel 1 = backup power per PowerGuard hardware design."""
    if relay_states.get(1):
        return
    publish_relay_command([RelayChannelState(channel=1, state=True)])
    relay_states[1] = True
    await socket_service.emit_relay_state({"channels": relay_states})


def publish_relay_command(channels: list[RelayChannelState]) -> bool:
    """Publish relay states to the Pi GPIO handler via MQTT."""
    if _client is None:
        logger.error("MQTT client not started — cannot publish relay command")
        return False

    payload = {
        "channels": [{"channel": c.channel, "state": c.state} for c in channels],
    }

    for ch in channels:
        relay_states[ch.channel] = ch.state

    result = _client.publish(
        settings.MQTT_RELAY_COMMAND_TOPIC,
        json.dumps(payload),
        qos=1,
    )
    result.wait_for_publish(timeout=5.0)
    logger.info("Relay command published: %s", payload)
    return result.is_published()


def start_mqtt(loop: asyncio.AbstractEventLoop) -> None:
    """Start the MQTT background loop (call from FastAPI lifespan startup)."""
    global _client, _loop

    _loop = loop
    _client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="powerguard-backend",
    )

    if settings.MQTT_USERNAME:
        _client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD or "")

    _client.on_connect = _on_connect
    _client.on_disconnect = _on_disconnect
    _client.on_message = _on_message

    _client.connect(
        settings.MQTT_BROKER_HOST,
        settings.MQTT_BROKER_PORT,
        keepalive=settings.MQTT_KEEPALIVE,
    )
    _client.loop_start()
    logger.info("MQTT background loop started")


def stop_mqtt() -> None:
    """Stop the MQTT client (call from FastAPI lifespan shutdown)."""
    global _client

    if _client is not None:
        _client.loop_stop()
        _client.disconnect()
        _client = None
        logger.info("MQTT client stopped")

    _connected.clear()


def is_connected() -> bool:
    return _connected.is_set()
