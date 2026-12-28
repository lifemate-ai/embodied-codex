#!/usr/bin/env bash
# Refresh prompt-time interoception state. Intended to be run periodically.
# On native Windows, run heartbeat_daemon.py directly.

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
# shellcheck source=_python.sh
source "$SCRIPT_DIR/_python.sh"
run_python "$SCRIPT_DIR/heartbeat_daemon.py"
