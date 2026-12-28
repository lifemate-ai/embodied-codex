"""JSONL buffer for passing transcriptions to hearing-hook.sh."""

from __future__ import annotations

import json
import logging
from typing import Any

from .config import BUFFER_FILE

try:
    import fcntl
except ModuleNotFoundError:  # Windows
    fcntl = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)


def append_to_buffer(entry: dict[str, Any]) -> None:
    """Atomically append a JSON entry to the hearing buffer file.

    Uses flock where available. Windows has no flock, but the worker is the only
    writer and hearing-hook.sh drains by renaming, so one write per entry suffices.
    """
    line = json.dumps(entry, ensure_ascii=False) + "\n"
    with open(BUFFER_FILE, "a", encoding="utf-8") as f:
        if fcntl is not None:
            fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.write(line)
            f.flush()
        finally:
            if fcntl is not None:
                fcntl.flock(f, fcntl.LOCK_UN)
