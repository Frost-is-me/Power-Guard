#!/usr/bin/env bash
# PowerGuard AI - Linux / Pi Test Mode
export POWERGUARD_MODE=test
echo "Starting PowerGuard AI in TEST / SIMULATION mode..."
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$PROJECT_ROOT/start.sh"
