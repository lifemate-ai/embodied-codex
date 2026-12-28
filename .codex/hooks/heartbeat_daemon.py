"""Refresh prompt-time interoception state. Intended to be run periodically."""

from __future__ import annotations

import datetime as dt
import json
import os

from body_state import (
    arousal_pct,
    mem_free_pct,
    phase,
    state_file,
    thermal_value,
    uptime_minutes,
)


def load_window(limit: int) -> list[dict]:
    try:
        window = json.loads(state_file().read_text(encoding="utf-8")).get("window", [])
        return window[-limit:] if limit and isinstance(window, list) else []
    except (OSError, ValueError, AttributeError):
        return []


def trend(entries: list[dict], key: str) -> str:
    values = [entry.get(key) for entry in entries if isinstance(entry.get(key), (int, float))]
    if len(values) < 3:
        return "stable"
    diff = values[-1] - values[-3]
    if diff > 5:
        return "rising"
    if diff < -5:
        return "falling"
    return "stable"


def main() -> None:
    window_size = max(1, int(os.environ.get("CODEX_INTEROCEPTION_WINDOW_SIZE") or 12))
    now = dt.datetime.now().astimezone()
    entry = {
        "ts": now.isoformat(timespec="seconds"),
        "arousal": arousal_pct() or 0,
        "mem_free": mem_free_pct() or 0,
        "thermal": thermal_value(),
    }
    window = [*load_window(window_size - 1), entry]
    payload = {
        "now": {**entry, "phase": phase(now.hour), "uptime_min": uptime_minutes() or 0},
        "window": window,
        "trend": {key: trend(window, key) for key in ("arousal", "mem_free")},
    }

    target = state_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_file = target.with_suffix(f"{target.suffix}.tmp")
    tmp_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_file.replace(target)


if __name__ == "__main__":
    main()
