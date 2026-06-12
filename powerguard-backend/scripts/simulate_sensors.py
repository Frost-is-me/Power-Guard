"""
Simulate Raspberry Pi sensor readings via MQTT.

Usage (with venv activated and Mosquitto running):
    python scripts/simulate_sensors.py
    python scripts/simulate_sensors.py --critical
"""

import argparse
import json
import random
import time

import paho.mqtt.client as mqtt

TOPIC = "powerguard/sensors"
BROKER = "localhost"
PORT = 1883


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate PowerGuard sensor MQTT messages")
    parser.add_argument("--critical", action="store_true", help="Send low-voltage critical reading")
    parser.add_argument("--interval", type=float, default=5.0, help="Seconds between messages")
    parser.add_argument("--count", type=int, default=0, help="Number of messages (0 = infinite)")
    args = parser.parse_args()

    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    client.connect(BROKER, PORT)
    client.loop_start()

    sent = 0
    print(f"Publishing to {TOPIC} every {args.interval}s (Ctrl+C to stop)")

    try:
        while args.count == 0 or sent < args.count:
            if args.critical:
                payload = {
                    "voltage": round(random.uniform(170, 178), 1),
                    "current": round(random.uniform(4, 6), 2),
                    "temperature": round(random.uniform(40, 48), 1),
                }
            else:
                payload = {
                    "voltage": round(random.uniform(220, 235), 1),
                    "current": round(random.uniform(2, 8), 2),
                    "temperature": round(random.uniform(32, 42), 1),
                }

            client.publish(TOPIC, json.dumps(payload), qos=1)
            print(f"  → {payload}")
            sent += 1
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
