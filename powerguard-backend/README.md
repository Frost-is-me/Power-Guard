# PowerGuard AI — Backend (NURAI 2026)

High-performance async backend for the Raspberry Pi 4 edge device. Ingests electrical telemetry (voltage, current, temperature) via MQTT, stores time-series data in PostgreSQL, streams live readings to a React dashboard via Socket.IO, and triggers the 4-channel relay module on critical events.

---

## Architecture

```
Raspberry Pi 4 (ACS712 + DS18B20 + Camera + Relay)
        │
        │  MQTT publish  →  powerguard/sensors
        │  MQTT subscribe ←  powerguard/relay/command
        ▼
┌─────────────────────────────────────────────────────┐
│  FastAPI + Socket.IO (app/main.py)                  │
│  ├── mqtt_service   → parse JSON, save DB, alert    │
│  ├── socket_service → emit live_telemetry           │
│  ├── ai_service     → ML / YOLO / Claude stubs      │
│  └── routes         → REST API for React dashboard  │
└─────────────────────────────────────────────────────┘
        │
        ▼
   PostgreSQL (asyncpg)
   ├── telemetry    (time-series readings)
   └── system_logs  (incidents + Arabic diagnostics)
```

---

## Prerequisites

| Component | Purpose |
|-----------|---------|
| Python 3.11+ | Runtime |
| PostgreSQL 14+ | Database (`powerguard` database) |
| Mosquitto MQTT | Message broker (runs on Pi or PC) |

---

## Setup

### 1. Create the database

```sql
CREATE DATABASE powerguard;
```

### 2. Configure environment

Edit `.env` in the project root:

```env
DATABASE_URL=sqlite+aiosqlite:///./data/powerguard.db
MQTT_BROKER_HOST=localhost
MQTT_BROKER_PORT=1883
GEMINI_API_KEY=your-gemini-api-key-here
POWERGUARD_MODE=test
HOST=0.0.0.0
PORT=8000
```

### 3. Install dependencies

```powershell
cd "c:\visual studio codes\Random Projects\PowerGuard\powerguard-backend"
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Start Mosquitto (if not already running)

```powershell
# Windows (after installing Mosquitto)
mosquitto -v

# Raspberry Pi
sudo systemctl start mosquitto
```

### 5. Run the server

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- Swagger UI: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health
- Socket.IO: ws://127.0.0.1:8000/socket.io

---

## File Reference

| File | Role |
|------|------|
| `app/config.py` | Loads `.env` via pydantic-settings (DB, MQTT, Claude API key) |
| `app/database.py` | SQLAlchemy 2.0 async engine + session factory |
| `app/models.py` | `Telemetry` and `SystemLog` ORM tables |
| `app/schemas.py` | Pydantic request/response models |
| `app/crud.py` | DB helpers (create/read telemetry & logs) |
| `app/services/mqtt_service.py` | MQTT subscriber on `powerguard/sensors`, relay publisher |
| `app/services/socket_service.py` | Socket.IO server, emits `live_telemetry` |
| `app/services/ai_service.py` | Stubs for TFLite, YOLOv8, Claude + threshold rules |
| `app/routes/analytics.py` | Historical charts, forecast, diagnostics |
| `app/routes/system_status.py` | Health snapshot + relay control |
| `app/main.py` | App entry — lifespan, CORS, router mounting, Socket.IO ASGI |

---

## MQTT Protocol

### Telemetry (Pi → Backend)

**Topic:** `powerguard/sensors`

```json
{
  "voltage": 228.5,
  "current": 4.2,
  "temperature": 38.1
}
```

Optional `timestamp` field (ISO-8601). Server assigns UTC now if omitted.

Simulate from your PC:

```powershell
mosquitto_pub -h localhost -t powerguard/sensors -m "{\"voltage\":228.5,\"current\":4.2,\"temperature\":38.1}"
```

Trigger a critical alert (low voltage → outage prediction):

```powershell
mosquitto_pub -h localhost -t powerguard/sensors -m "{\"voltage\":175.0,\"current\":4.2,\"temperature\":38.1}"
```

### Relay commands (Backend → Pi)

**Topic:** `powerguard/relay/command`

```json
{
  "channels": [
    {"channel": 1, "state": true},
    {"channel": 2, "state": false}
  ]
}
```

Channel 1 = backup power (auto-triggered on CRITICAL events).

---

## REST API

### Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/analytics/telemetry?limit=500&hours=24` | Historical data for Recharts |
| GET | `/api/analytics/telemetry/latest` | Most recent reading |
| GET | `/api/analytics/logs?limit=50` | Incident history |
| GET | `/api/analytics/forecast` | 24h outage forecast stub |
| POST | `/api/analytics/diagnose` | Run YOLO + Claude diagnostic stub |

### System Status

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/status/health` | Dashboard health snapshot |
| GET | `/api/status/relay` | Current relay channel states |
| POST | `/api/status/relay` | Manual relay override |
| GET | `/api/status/logs` | Recent incidents |

### Relay control example

```powershell
curl -X POST http://127.0.0.1:8000/api/status/relay ^
  -H "Content-Type: application/json" ^
  -d "{\"channels\":[{\"channel\":1,\"state\":true},{\"channel\":2,\"state\":false}]}"
```

---

## Socket.IO Events (Server → React)

Connect your React app to `http://localhost:8000`:

```javascript
import { io } from "socket.io-client";

const socket = io("http://localhost:8000");

socket.on("live_telemetry", (data) => {
  // { id, timestamp, voltage, current, temperature }
  console.log("Live reading:", data);
});

socket.on("system_alert", (data) => {
  // { id, event_type, severity, description_ar, relay_triggered }
  console.log("Alert:", data);
});

socket.on("relay_state", (data) => {
  // { channels: { "1": true, "2": false, ... } }
  console.log("Relay:", data);
});
```

---

## Data Pipeline (per MQTT message)

1. JSON parsed and validated → saved to `telemetry` table
2. `live_telemetry` emitted via Socket.IO
3. Last 60 readings fed to ML outage forecast stub
4. Threshold rules check voltage / current / temperature
5. If incident detected → Arabic diagnostic generated → saved to `system_logs`
6. `system_alert` emitted; relay channel 1 auto-ON if CRITICAL

---

## Thresholds (Phase 1 rule-based)

| Reading | Warning | Critical |
|---------|---------|----------|
| Voltage | < 200 V or > 250 V | < 180 V or > 270 V |
| Current | > 25 A (theft suspicion) | > 28 A |
| Temperature | > 45 °C | > 55 °C |

---

## Raspberry Pi Integration Notes

Your Pi Python script should:

1. Read ACS712 (current), voltage divider (voltage), DS18B20 (temperature)
2. Publish JSON to `powerguard/sensors` every few seconds
3. Subscribe to `powerguard/relay/command` and toggle GPIO pins on the 4-channel relay module

Example Pi publisher (minimal):

```python
import json, time
import paho.mqtt.client as mqtt

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect("localhost", 1883)
while True:
    payload = {"voltage": read_voltage(), "current": read_current(), "temperature": read_temp()}
    client.publish("powerguard/sensors", json.dumps(payload))
    time.sleep(5)
```

---

## Phase 2 (not yet implemented)

- Deploy TensorFlow Lite model on Pi for real outage prediction
- Wire YOLOv8 to Camera Module V2 for visual fault detection
- Connect Claude 3 Haiku API for live Arabic diagnostics
- Alembic migrations instead of `create_all` on startup
