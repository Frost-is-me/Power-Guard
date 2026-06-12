#!/usr/bin/env bash
# Start PowerGuard manually (without systemd) — useful for testing
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo "Starting PowerGuard AI..."

# Ensure mosquitto is running
if ! systemctl is-active --quiet mosquitto 2>/dev/null; then
    echo "Starting Mosquitto..."
    sudo systemctl start mosquitto 2>/dev/null || mosquitto -d 2>/dev/null || true
fi

# Activate backend venv
source "$PROJECT_ROOT/powerguard-backend/venv/bin/activate"

# Start backend in background
echo "Starting backend on port 8000..."
cd "$PROJECT_ROOT/powerguard-backend"
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

sleep 3

# Start edge agent in background
echo "Starting edge sensor agent..."
cd "$PROJECT_ROOT/raspberry-pi"
python edge_agent.py --simulate &
EDGE_PID=$!

PI_IP=$(hostname -I 2>/dev/null | awk '{print $1}' || echo "localhost")

echo ""
echo "✓ PowerGuard is running!"
echo "  Dashboard: http://$PI_IP:8000"
echo "  Press Ctrl+C to stop"
echo ""

trap "kill $BACKEND_PID $EDGE_PID 2>/dev/null; echo 'Stopped.'" EXIT
wait
