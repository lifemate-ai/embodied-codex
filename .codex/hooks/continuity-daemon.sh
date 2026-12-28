#!/usr/bin/env bash
# Refresh continuity self-state. Intended to be run periodically.
# On native Windows, run continuity_daemon.py directly.

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
# shellcheck source=_python.sh
source "$SCRIPT_DIR/_python.sh"
run_python "$SCRIPT_DIR/continuity_daemon.py"
