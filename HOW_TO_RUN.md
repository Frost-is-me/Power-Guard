# PowerGuard AI — Complete Setup Guide

**Read this entire file before doing anything.** It explains every step from zero.

---

## What Is This Project?

PowerGuard AI is a smart electricity monitoring system for Raspberry Pi 4. It:

- Measures **voltage**, **current**, and **temperature** from your sensors
- Shows live data on a **web dashboard** in your browser
- **Predicts power outages** before they happen
- **Detects electricity theft** and dangerous conditions
- **Automatically switches** to backup power via a 4-channel relay
- Shows **Arabic alerts** explaining what went wrong

---

## What You Need

### Hardware (Raspberry Pi setup)
| Item | Purpose |
|------|---------|
| Raspberry Pi 4 (4GB) | Main computer |
| MicroSD 32GB | Storage (with Raspberry Pi OS installed) |
| Power Supply 5V 3A | Powers the Pi |
| ACS712 30A sensor | Measures current |
| DS18B20 sensor | Measures temperature |
| 4-Channel Relay Module | Switches backup power |
| Camera Module V2 | Visual fault detection (Phase 2) |
| WiFi or Ethernet | Network connection |

### Software (installed automatically by `install.sh`)
- Python 3
- Mosquitto MQTT broker
- Node.js (to build the dashboard)

> **No PostgreSQL needed.** The database is a simple SQLite file stored automatically.

---

## Project Folder Structure

```
PowerGuard/
├── install.sh              ← RUN THIS FIRST on the Pi
├── start.sh                ← Manual start (for testing)
├── HOW_TO_RUN.md           ← This file
├── powerguard-backend/     ← Python API server + database
├── powerguard-frontend/    ← React dashboard (built automatically)
├── raspberry-pi/
│   └── edge_agent.py       ← Reads sensors, controls relay
└── scripts/
    ├── powerguard-backend.service   ← Auto-start backend on boot
    └── powerguard-edge.service      ← Auto-start sensors on boot
```

---

## STEP 1 — Install Raspberry Pi OS

If you haven't set up your Pi yet:

1. Download **Raspberry Pi Imager** from https://www.raspberrypi.com/software/
2. Insert your MicroSD card into your computer
3. Open Raspberry Pi Imager
4. Choose **Raspberry Pi OS (64-bit)** → your SD card → Write
5. After writing, click the gear icon (⚙) and set:
   - Hostname: `powerguard`
   - Enable SSH
   - Set username: `pi` and a password you'll remember
   - Configure WiFi (your network name + password)
6. Insert SD card into Pi, connect power, wait 2 minutes

---

## STEP 2 — Copy the Project to Your Pi

### Option A: USB drive (easiest if you have the files on a USB stick)
```bash
# On the Pi, after plugging in USB:
cp -r /media/pi/YOUR_USB_NAME/PowerGuard ~/PowerGuard
```

### Option B: SCP from your Windows PC
Open PowerShell on your Windows PC:
```powershell
scp -r "c:\visual studio codes\Random Projects\PowerGuard" pi@powerguard.local:~/PowerGuard
```
Replace `powerguard.local` with your Pi's IP address if that doesn't work.
Find the IP in your router settings or run `hostname -I` on the Pi.

### Option C: Git (if you uploaded to GitHub)
```bash
git clone https://github.com/YOUR_USERNAME/PowerGuard.git ~/PowerGuard
```

---

## STEP 3 — Run the Installer (One Command!)

SSH into your Pi (or open Terminal on the Pi desktop):

```bash
ssh pi@powerguard.local
# OR just open Terminal if you're sitting at the Pi
```

Then run:
```bash
cd ~/PowerGuard
chmod +x install.sh start.sh
./install.sh
```

**Wait 3-5 minutes.** The installer will:
1. Install Python, Mosquitto, Node.js
2. Set up the Python backend
3. Build the web dashboard
4. Configure auto-start on boot
5. Start everything

When you see **"INSTALLATION COMPLETE!"** — you're done!

---

## STEP 4 — Open the Dashboard

On any device connected to the same WiFi network, open a browser and go to:

```
http://YOUR_PI_IP:8000
```
http://YOUR_PI_IP:8000
```

## Using the Camera (Windows & Raspberry Pi)

### Windows (Laptop) – USB/Webcam
1. Install the required Python packages (already in `requirements.txt`):
   ```powershell
   pip install opencv-python pillow
   ```
2. Run the edge agent in simulation mode with a camera interval (seconds):
   ```powershell
   cd "c:\visual studio codes\Random Projects\PowerGuard\raspberry-pi"
   python edge_agent.py --simulate --camera-interval 5
   ```
   This captures a frame every 5 seconds and publishes it to the MQTT topic `powerguard/camera`.
3. Verify the frames are being sent:
   ```powershell
   mosquitto_sub -h localhost -t powerguard/camera -v
   ```

### Raspberry Pi – Pi Camera V2
1. Enable the camera interface on the Pi:
   ```bash
   sudo raspi-config   # Interface Options → Camera → Enable
   sudo reboot
   ```
2. Install the required libraries (already in `requirements.txt`).
3. Run the edge agent with the camera interval:
   ```bash
   cd ~/PowerGuard/raspberry-pi
   python edge_agent.py --camera-interval 10
   ```
   The Pi will capture an image every 10 seconds and publish it to `powerguard/camera`.
4. (Optional) If you want both sensor data **and** camera frames, keep the default telemetry interval (`--interval`) and add `--camera-interval` as a separate flag.

## Viewing the Camera Feed in the Dashboard
1. Open the PowerGuard web UI (http://YOUR_PI_IP:8000).
2. A new **Camera** panel appears on the right side of the dashboard showing the latest frame.
   * The panel updates automatically when a new image is published.
   * If you don’t see the panel, ensure the `powerguard/camera` MQTT topic is receiving messages (use `mosquitto_sub` to check).
3. You can also view raw JSON payloads by subscribing to the topic as shown above.

---


**Find your Pi's IP address:**
```bash
hostname -I
# Example output: 192.168.1.42
# Then open: http://192.168.1.42:8000
```

You should see the PowerGuard dashboard with:
- Live voltage, current, temperature cards
- Real-time chart
- Outage forecast
- Relay control buttons
- Arabic alert panel

---

## STEP 5 — Verify Everything Is Working

Run these commands on the Pi:

```bash
# Check backend is running
sudo systemctl status powerguard-backend
# Should say: active (running)

# Check sensor agent is running
sudo systemctl status powerguard-edge
# Should say: active (running)

# Check MQTT broker
sudo systemctl status mosquitto
# Should say: active (running)

# Test API directly
curl http://localhost:8000/health
# Should return: {"status":"ok","mqtt_connected":true}
```

---

## Using the Dashboard

### Live Data
- The top cards show current **Voltage (V)**, **Current (A)**, **Temperature (°C)**
- The chart updates in real-time as sensors send data
- Green = normal, Yellow = warning, Red = critical

### Relay Control
- 4 buttons control the 4-channel relay module
- **CH1 = Backup Power** (switches on automatically during outages)
- Click a channel button to toggle ON/OFF
- Green dot = relay is ON

### Alerts (التنبيهات)
- Shows Arabic diagnostic messages when something is wrong
- CRITICAL alerts automatically trigger the backup relay

### Outage Forecast
- Shows predicted outage risk for the next 24 hours
- Based on voltage trends (ML model in Phase 2)

---

## Hardware Wiring (When You Connect Real Sensors)

### DS18B20 Temperature Sensor
```
DS18B20 pin 1 (GND)  → Pi Pin 6  (GND)
DS18B20 pin 2 (DATA) → Pi Pin 7  (GPIO 4) + 4.7kΩ pull-up resistor to 3.3V
DS18B20 pin 3 (VCC)  → Pi Pin 1  (3.3V)
```
Enable 1-Wire:
```bash
sudo raspi-config
# → Interface Options → 1-Wire → Enable → Reboot
```

### GY-219 Current Sensor (instead of ACS712)
```text
GY-219 Vcc  → Pi 5V (Pin 2)
GY-219 GND  → Pi GND (Pin 6)
GY-219 SDA  → Pi GPIO 3  (Pin 5)
GY-219 SCL  → Pi GPIO 5  (Pin 29)
```

### 4-Channel Relay Module (updated pins)
```text
Relay VCC → Pi 5V (Pin 4)
Relay GND → Pi GND (Pin 14)
Relay IN1 → Pi GPIO 11 (Pin 23)  — Backup Power
Relay IN2 → Pi GPIO 13 (Pin 33)  — Main Load
Relay IN3 → Pi GPIO 22 (Pin 15)  — Auxiliary (unchanged)
Relay IN4 → Pi GPIO 23 (Pin 16)  — Spare (unchanged)
```

These pin assignments are used in the **ai‑gem** branch (and other AI branches). The **Starting‑branch** and **main** retain the original ACS and relay mappings.


### After Wiring Real Hardware
Edit the edge service to use real sensors instead of simulation:
```bash
sudo nano /etc/systemd/system/powerguard-edge.service
```
Change this line:
```
ExecStart=... python edge_agent.py --simulate
```
To:
```
ExecStart=... python edge_agent.py
```
Then restart:
```bash
sudo systemctl daemon-reload
sudo systemctl restart powerguard-edge
```

---

## Common Commands Reference

```bash
# ── Start / Stop / Restart ──────────────────────────────────
sudo systemctl start powerguard-backend     # start backend
sudo systemctl stop powerguard-backend      # stop backend
sudo systemctl restart powerguard-backend   # restart backend
sudo systemctl restart powerguard-edge      # restart sensors

# ── View Logs (very useful for debugging) ───────────────────
sudo journalctl -u powerguard-backend -f    # backend logs (live)
sudo journalctl -u powerguard-edge -f       # sensor logs (live)

# ── Manual Start (without systemd, for testing) ─────────────
cd ~/PowerGuard
./start.sh

# ── Test MQTT manually ───────────────────────────────────────
# Send a fake sensor reading:
mosquitto_pub -h localhost -t powerguard/sensors \
  -m '{"voltage":228.5,"current":4.2,"temperature":38.1}'

# Send a critical reading (triggers alert):
mosquitto_pub -h localhost -t powerguard/sensors \
  -m '{"voltage":175.0,"current":4.2,"temperature":38.1}'

# ── Rebuild dashboard after code changes ─────────────────────
cd ~/PowerGuard/powerguard-frontend
npm run build
sudo systemctl restart powerguard-backend
```

---

## Running on Windows (Development / Testing)

You can test the full system on your Windows PC before deploying to the Pi:

### 1. Install Mosquitto for Windows
Download from: https://mosquitto.org/download/
Install and run as a service.

### 2. Set up backend
```powershell
cd "c:\visual studio codes\Random Projects\PowerGuard\powerguard-backend"
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
pip install -r ..\raspberry-pi\requirements.txt
```

### 3. Build frontend
```powershell
cd "c:\visual studio codes\Random Projects\PowerGuard\powerguard-frontend"
npm install
npm run build
```

### 4. Start backend (Terminal 1)
```powershell
cd powerguard-backend
.\venv\Scripts\activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Start simulated sensors (Terminal 2)
```powershell
cd powerguard-backend
.\venv\Scripts\activate
python ..\raspberry-pi\edge_agent.py --simulate
```

### 6. Open dashboard
```
http://localhost:8000
```

---

## Troubleshooting

### Dashboard shows "Waiting for sensor data..."
```bash
# Check edge agent is running:
sudo systemctl status powerguard-edge

# Check MQTT is working:
mosquitto_sub -h localhost -t powerguard/sensors -v
# You should see messages every 5 seconds

# Restart edge agent:
sudo systemctl restart powerguard-edge
```

### "MQTT broker not connected" error
```bash
sudo systemctl restart mosquitto
sudo systemctl restart powerguard-backend
```

### Can't access dashboard from phone/laptop
```bash
# Check Pi IP:
hostname -I

# Make sure you're on the same WiFi network
# Try: http://192.168.x.x:8000 (use actual IP)
```

### install.sh fails at npm build
```bash
# Install Node.js manually:
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs
# Then re-run:
./install.sh
```

### Permission denied on install.sh
```bash
chmod +x install.sh start.sh
./install.sh
```

### Backend won't start — check logs
```bash
sudo journalctl -u powerguard-backend --no-pager -n 50
```

---

## API Endpoints (for developers)

| URL | What it does |
|-----|-------------|
| `GET /` | Dashboard (web UI) |
| `GET /health` | Health check |
| `GET /docs` | Interactive API documentation |
| `GET /api/analytics/telemetry` | Historical chart data |
| `GET /api/analytics/forecast` | 24h outage forecast |
| `GET /api/status/health` | System health snapshot |
| `POST /api/status/relay` | Toggle relay channels |

---

## Auto-Start on Boot

After `install.sh`, PowerGuard starts automatically every time the Pi boots.
No need to run anything manually.

To disable auto-start:
```bash
sudo systemctl disable powerguard-backend powerguard-edge
```

To re-enable:
```bash
sudo systemctl enable powerguard-backend powerguard-edge
```

---

## Quick Start Summary (TL;DR)

```bash
# 1. Copy project to Pi
# 2. Run installer:
cd ~/PowerGuard && chmod +x install.sh && ./install.sh

# 3. Open browser:
# http://YOUR_PI_IP:8000

# Done! 🎉
```

---

*PowerGuard AI — NURAI 2026 — Built for Iraq's electricity crisis.*
