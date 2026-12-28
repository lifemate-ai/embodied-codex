"""Inject prompt-time interoception into Codex via the UserPromptSubmit hook."""

from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from body_state import arousal_pct, mem_free_pct, phase, state_file, uptime_minutes

REPO_DIR = Path(__file__).resolve().parents[2]
CONTEXT_SCRIPTS = (
    ("./scripts/interoception.ts",),
    ("./scripts/attention-state.ts",),
    ("./scripts/continuity-daemon.ts", "summary"),
)
ARROWS = {"rising": "↑", "falling": "↓", "stable": "→"}


def current_snapshot() -> str:
    now = dt.datetime.now().astimezone()
    parts = [f"time={now:%H:%M:%S} day={now:%a} date={now:%Y-%m-%d} phase={phase(now.hour)}"]
    for label, value, unit in (
        ("arousal", arousal_pct(), "%"),
        ("mem_free", mem_free_pct(), "%"),
        ("uptime", uptime_minutes(), "min"),
    ):
        if value is not None:
            parts.append(f"{label}={value}{unit}")
    return "[interoception] " + " ".join(parts) + " (prompt-time snapshot)"


def state_snapshot() -> str | None:
    try:
        payload = json.loads(state_file().read_text(encoding="utf-8"))
        now = payload.get("now", {})
        trend = payload.get("trend", {})
        try:
            observed_at = dt.datetime.fromisoformat(now["ts"])
        except (KeyError, TypeError, ValueError):
            observed_at = dt.datetime.now().astimezone()
        return (
            "[interoception] "
            f"time={observed_at:%H:%M:%S} "
            f"day={observed_at:%a} "
            f"date={observed_at:%Y-%m-%d} "
            f"phase={now.get('phase', phase(observed_at.hour))} "
            f"arousal={now.get('arousal', '?')}%({ARROWS.get(trend.get('arousal'), '→')}) "
            f"thermal={now.get('thermal', '?')} "
            f"mem_free={now.get('mem_free', '?')}%({ARROWS.get(trend.get('mem_free'), '→')}) "
            f"uptime={now.get('uptime_min', '?')}min "
            f"heartbeats={len(payload.get('window', []))}"
        )
    except Exception:
        return None


def run_context_script(bun: str, script: tuple[str, ...]) -> str:
    try:
        return subprocess.run(
            [bun, "run", *script],
            cwd=REPO_DIR,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            encoding="utf-8",
            errors="replace",
            timeout=8,
            check=False,
        ).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def main() -> None:
    parts = [state_snapshot() or current_snapshot()]
    bun = shutil.which("bun")
    if bun:
        with ThreadPoolExecutor() as pool:
            parts += pool.map(lambda script: run_context_script(bun, script), CONTEXT_SCRIPTS)

    # ASCII-escaped JSON survives whatever code page a Windows console uses.
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": "\n".join(part for part in parts if part),
                }
            }
        )
    )


if __name__ == "__main__":
    main()
