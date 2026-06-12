#!/usr/bin/env bash
# =============================================================================
# PowerGuard AI — One-Click Installer for Raspberry Pi
# Run:  chmod +x install.sh && ./install.sh
# =============================================================================
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║       PowerGuard AI — Installer              ║"
echo "║       NURAI 2026 Competition                 ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

# ── 1. System packages ────────────────────────────────────────────────────────
echo "▶ Step 1/6: Installing system packages..."
sudo apt-get update -qq
sudo apt-get install -y -qq \
    python3 python3-venv python3-pip \
    mosquitto mosquitto-clients \
    curl git

# Node.js (for building the dashboard)
if ! command -v node &>/dev/null || [[ "$(node -v | cut -d. -f1 | tr -d v)" -lt 18 ]]; then
    echo "  Installing Node.js 20..."
    curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
    sudo apt-get install -y -qq nodejs
fi

# GPIO library (only works on real Pi — ignore errors on other machines)
sudo apt-get install -y -qq python3-rpi.gpio 2>/dev/null || true

echo "  ✓ System packages installed"

# ── 2. Mosquitto MQTT broker ──────────────────────────────────────────────────
echo "▶ Step 2/6: Starting MQTT broker..."
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
echo "  ✓ Mosquitto running"

# ── 3. Python backend ─────────────────────────────────────────────────────────
echo "▶ Step 3/6: Setting up Python backend..."
cd "$PROJECT_ROOT/powerguard-backend"

if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
pip install -r "$PROJECT_ROOT/raspberry-pi/requirements.txt" -q
deactivate
echo "  ✓ Backend ready"

# ── 4. Frontend dashboard ─────────────────────────────────────────────────────
echo "▶ Step 4/6: Building dashboard (this takes 1-2 minutes)..."
cd "$PROJECT_ROOT/powerguard-frontend"
npm install --silent 2>/dev/null
npm run build
echo "  ✓ Dashboard built"

# ── 5. Systemd services (auto-start on boot) ──────────────────────────────────
echo "▶ Step 5/6: Installing auto-start services..."

# Patch service files with actual project path
PI_USER="${SUDO_USER:-$USER}"
PI_HOME=$(eval echo "~$PI_USER")
ACTUAL_PATH="$PROJECT_ROOT"

for svc in powerguard-backend powerguard-edge; do
    sed "s|/home/pi/PowerGuard|$ACTUAL_PATH|g; s|User=pi|User=$PI_USER|g" \
        "$PROJECT_ROOT/scripts/${svc}.service" | \
        sudo tee "/etc/systemd/system/${svc}.service" > /dev/null
done

sudo systemctl daemon-reload
sudo systemctl enable powerguard-backend powerguard-edge
echo "  ✓ Services installed"

# ── 6. Start everything ───────────────────────────────────────────────────────
echo "▶ Step 6/6: Starting PowerGuard..."
sudo systemctl restart powerguard-backend
sleep 3
sudo systemctl restart powerguard-edge
sleep 2

# Get Pi IP address
PI_IP=$(hostname -I | awk '{print $1}')

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║          ✓ INSTALLATION COMPLETE!            ║"
echo "╚══════════════════════════════════════════════╝"
echo ""
echo "  Open your dashboard in a browser:"
echo ""
echo "    → http://$PI_IP:8000"
echo "    → http://localhost:8000  (on the Pi itself)"
echo ""
echo "  API docs:  http://$PI_IP:8000/docs"
echo ""
echo "  Useful commands:"
echo "    sudo systemctl status powerguard-backend   # check backend"
echo "    sudo systemctl status powerguard-edge      # check sensors"
echo "    sudo systemctl restart powerguard-backend  # restart"
echo "    sudo journalctl -u powerguard-backend -f   # view logs"
echo ""
echo "  Read HOW_TO_RUN.md for full instructions."
echo ""
