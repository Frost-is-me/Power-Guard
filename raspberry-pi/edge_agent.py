#!/usr/bin/env python3
"""
PowerGuard AI — Raspberry Pi Edge Agent

Reads sensors (or simulates them) and publishes to MQTT.
Listens for relay commands and toggles the 4-channel relay module.

Usage:
    python edge_agent.py                  # auto-detect hardware
    python edge_agent.py --simulate       # force simulation (no GPIO needed)
    python edge_agent.py --interval 5     # seconds between readings
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import random
import signal
import sys
import time
from typing import Any
import cv2
import base64
from datetime import datetime
import platform

import paho.mqtt.client as mqtt

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BROKER = os.getenv("MQTT_BROKER_HOST", "localhost")
PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
TELEMETRY_TOPIC = "powerguard/sensors"
CAMERA_TOPIC = "powerguard/camera"

# BCM pin numbers for 4-channel relay module
RELAY_PINS = {1: 17, 2: 27, 3: 22, 4: 23}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | edge | %(message)s",
)
logger = logging.getLogger("powerguard.edge")

# ---------------------------------------------------------------------------
# GPIO (optional — only on real Raspberry Pi)
# ---------------------------------------------------------------------------

GPIO = None
HAS_GPIO = False

try:
    import RPi.GPIO as GPIO  # type: ignore[no-redef]

    HAS_GPIO = True
except ImportError:
    pass


def setup_gpio() -> None:
    if not HAS_GPIO:
        return
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    for pin in RELAY_PINS.values():
        GPIO.setup(pin, GPIO.OUT)
        GPIO.output(pin, GPIO.HIGH)  # relay modules are often active-LOW
    logger.info("GPIO initialized — relay pins %s", list(RELAY_PINS.values()))


def set_relay(channel: int, state: bool) -> None:
    if not HAS_GPIO:
        logger.info("[SIM] Relay CH%d → %s", channel, "ON" if state else "OFF")
        return
    pin = RELAY_PINS.get(channel)
    if pin is None:
        return
    # Active-LOW relay: LOW = ON, HIGH = OFF
    GPIO.output(pin, GPIO.LOW if state else GPIO.HIGH)
    logger.info("Relay CH%d (GPIO %d) → %s", channel, pin, "ON" if state else "OFF")


# ---------------------------------------------------------------------------
# Sensors
# ---------------------------------------------------------------------------

def read_ds18b20() -> float | None:
    """Read DS18B20 temperature from 1-Wire bus."""
    base = "/sys/bus/w1/devices"
    if not os.path.isdir(base):
        return None
    for folder in os.listdir(base):
        if folder.startswith("28-"):
            path = f"{base}/{folder}/w1_slave"
            try:
                with open(path) as f:
                    lines = f.read().strip().split("\n")
                if lines[-1].strip() == "YES":
                    equals = lines[0].index("t=")
                    return int(lines[0][equals + 2:]) / 1000.0
            except OSError:
                pass
    return None


def read_voltage() -> float | None:
    """
    Read voltage from MCP3008 ADC channel 0.
    Returns None if hardware not available.
    """
    try:
        import spidev  # type: ignore

        spi = spidev.SpiDev()
        spi.open(0, 0)
        spi.max_speed_hz = 135000
        # MCP3008 channel 0
        resp = spi.xfer2([1, (8 + 0) << 4, 0])
        adc = ((resp[1] & 3) << 8) + resp[2]
        spi.close()
        # Scale: 0-1023 → 0-300V (depends on your voltage divider)
        return round((adc / 1023.0) * 300.0, 1)
    except Exception:
        return None


def read_current() -> float | None:
    """Read ACS712 30A current sensor via MCP3008 channel 1."""
    try:
        import spidev  # type: ignore

        spi = spidev.SpiDev()
        spi.open(0, 0)
        spi.max_speed_hz = 135000
        resp = spi.xfer2([1, (8 + 1) << 4, 0])
        adc = ((resp[1] & 3) << 8) + resp[2]
        spi.close()
        # ACS712 30A: 66mV/A, 2.5V zero point, 3.3V ref
        voltage = (adc / 1023.0) * 3.3
        current = (voltage - 2.5) / 0.066
        return round(max(0, current), 2)
    except Exception:
        return None


_sim_voltage = 228.0
_sim_current = 4.0
_sim_temp = 35.0


def read_simulated() -> dict[str, float]:
    """Generate realistic Iraqi grid telemetry with occasional dips."""
    global _sim_voltage, _sim_current, _sim_temp

    # Random walk with occasional voltage sag (simulates grid instability)
    _sim_voltage += random.uniform(-2.0, 1.5)
    if random.random() < 0.02:
        _sim_voltage = random.uniform(170, 195)

    _sim_voltage = max(160, min(245, _sim_voltage))
    _sim_current += random.uniform(-0.3, 0.3)
    _sim_current = max(1.0, min(12.0, _sim_current))
    _sim_temp += random.uniform(-0.5, 0.8)
    _sim_temp = max(28, min(52, _sim_temp))

    return {
        "voltage": round(_sim_voltage, 1),
        "current": round(_sim_current, 2),
        "temperature": round(_sim_temp, 1),
    }


def read_sensors(simulate: bool) -> dict[str, float]:
    if simulate or not HAS_GPIO:
        return read_simulated()

    temp = read_ds18b20()
    voltage = read_voltage()
    current = read_current()

    if temp is None and voltage is None and current is None:
        logger.warning("No hardware sensors found — falling back to simulation")
        return read_simulated()

    sim = read_simulated()
    return {
        "voltage": voltage if voltage is not None else sim["voltage"],
        "current": current if current is not None else sim["current"],
        "temperature": temp if temp is not None else sim["temperature"],
    }


# ---------------------------------------------------------------------------
# MQTT callbacks
# ---------------------------------------------------------------------------

def on_connect(client: mqtt.Client, userdata: Any, connect_flags: Any, reason_code: mqtt.ReasonCode, properties: Any = None) -> None:
    if reason_code.is_failure:
        logger.error("MQTT connect failed: %s", reason_code)
        return
    logger.info("Connected to MQTT broker %s:%d", BROKER, PORT)
    client.subscribe(RELAY_TOPIC, qos=1)
    logger.info("Subscribed to %s", RELAY_TOPIC)


def on_message(client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage) -> None:
    try:
        payload = json.loads(message.payload.decode("utf-8"))
        for ch in payload.get("channels", []):
            set_relay(int(ch["channel"]), bool(ch["state"]))
    except (json.JSONDecodeError, KeyError, ValueError) as exc:
        logger.error("Bad relay command: %s", exc)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

running = True


def shutdown(sig, frame):
    global running
    running = False
    logger.info("Shutting down...")


def main() -> None:
    parser = argparse.ArgumentParser(description="PowerGuard Pi Edge Agent")
    parser.add_argument("--simulate", action="store_true", help="Force sensor simulation")
    parser.add_argument("--camera-interval", type=float, default=0.0, help="Seconds between camera captures (0 to disable)")
    args = parser.parse_args()

    simulate = args.simulate or not HAS_GPIO
    if simulate:
        logger.info("Running in SIMULATION mode (no real sensors)")
    else:
        setup_gpio()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="powerguard-edge",
    )
    client.on_connect = on_connect
    client.on_message = on_message

    while running:
        try:
            client.connect(BROKER, PORT, keepalive=60)
            break
        except Exception as exc:
            logger.warning("MQTT not ready (%s), retrying in 3s...", exc)
            time.sleep(3)

    client.loop_start()
    logger.info("Publishing telemetry every %.1fs to %s", args.interval, TELEMETRY_TOPIC)

    last_cam_time = 0.0
    while running:
        now = time.time()
        reading = read_sensors(simulate)
        client.publish(TELEMETRY_TOPIC, json.dumps(reading), qos=1)
        logger.info("Published: V=%.1f  I=%.2f  T=%.1f", reading["voltage"], reading["current"], reading["temperature"])
        if args.camera_interval > 0 and (now - last_cam_time) >= args.camera_interval:
            # Capture image
            if platform.system() == "Windows":
                cap = cv2.VideoCapture(0)
                ret, frame = cap.read()
                cap.release()
            else:
                cam = cv2.VideoCapture(0)
                ret, frame = cam.read()
                cam.release()
            if ret:
                _, buf = cv2.imencode('.jpg', frame)
                b64_img = base64.b64encode(buf.tobytes()).decode('utf-8')
                payload = json.dumps({"timestamp": datetime.utcnow().isoformat(), "image": b64_img, "type": "visual"})
                client.publish(CAMERA_TOPIC, payload, qos=1)
                logger.info("Published camera frame")
            else:
                logger.warning("Camera capture failed")
            last_cam_time = now
        time.sleep(args.interval)


    client.loop_stop()
    client.disconnect()
    if HAS_GPIO and not simulate:
        GPIO.cleanup()
    logger.info("Edge agent stopped")


if __name__ == "__main__":
    main()
