#!/usr/bin/env bash
# PowerGuard AI - Linux / Pi Live AI Mode
export POWERGUARD_MODE=real
echo "Starting PowerGuard AI in LIVE AI mode..."
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$PROJECT_ROOT/start.sh"
