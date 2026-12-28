"""Machine-state readings shared by the interoception hooks (Windows / Linux / macOS).

Standard library only and Python 3.9 compatible, so the hooks run on a bare interpreter.
"""

from __future__ import annotations

import ctypes
import glob
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Writers (cron, launchd) and readers (Codex) can see different TMPDIR values on
# POSIX, so the shared location is fixed there. scripts/attention-lib.ts mirrors this.
SHARED_TEMP_DIR = Path(tempfile.gettempdir() if sys.platform == "win32" else "/tmp")


def state_file() -> Path:
    override = os.environ.get("CODEX_INTEROCEPTION_STATE_FILE")
    return Path(override) if override else SHARED_TEMP_DIR / "interoception_state.json"


def phase(hour: int) -> str:
    if 5 <= hour < 10:
        return "morning"
    if 10 <= hour < 12:
        return "late_morning"
    if 12 <= hour < 14:
        return "midday"
    if 14 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 20:
        return "evening"
    if 20 <= hour < 23:
        return "night"
    return "late_night"


def _command_output(*args: str) -> str:
    return subprocess.run(
        args,
        check=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        encoding="utf-8",
        errors="replace",
        timeout=2,
    ).stdout


def _windows_cpu_percent(interval: float = 0.1) -> int:
    def sample() -> tuple[int, int]:
        idle, kernel, user = (ctypes.c_ulonglong() for _ in range(3))
        if not ctypes.windll.kernel32.GetSystemTimes(
            ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
        ):
            raise OSError("GetSystemTimes failed")
        # Kernel time already includes idle time.
        return idle.value, kernel.value + user.value

    idle_before, total_before = sample()
    time.sleep(interval)
    idle_after, total_after = sample()
    total = total_after - total_before
    if total <= 0:
        return 0
    return round((1 - (idle_after - idle_before) / total) * 100)


def arousal_pct() -> int | None:
    """CPU pressure: load average per core, or current CPU use on Windows."""
    try:
        if sys.platform == "win32":
            value = _windows_cpu_percent()
        else:
            value = round(os.getloadavg()[0] / (os.cpu_count() or 1) * 100)
        return max(0, min(100, value))
    except Exception:
        return None


class _MemoryStatus(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_ulong),
        ("load_pct", ctypes.c_ulong),
        ("total_phys", ctypes.c_ulonglong),
        ("avail_phys", ctypes.c_ulonglong),
        ("total_page", ctypes.c_ulonglong),
        ("avail_page", ctypes.c_ulonglong),
        ("total_virtual", ctypes.c_ulonglong),
        ("avail_virtual", ctypes.c_ulonglong),
        ("avail_extended", ctypes.c_ulonglong),
    ]


def mem_free_pct() -> int | None:
    try:
        if sys.platform == "win32":
            status = _MemoryStatus(length=ctypes.sizeof(_MemoryStatus))
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            return round(status.avail_phys / status.total_phys * 100)

        if sys.platform == "darwin":
            pages = {
                key.strip(): int(value)
                for key, value in re.findall(
                    r"^(Pages [^:]+):\s+(\d+)\.?$", _command_output("vm_stat"), re.MULTILINE
                )
            }
            free = pages["Pages free"] + pages.get("Pages speculative", 0)
            total = free + sum(
                pages.get(f"Pages {kind}", 0) for kind in ("active", "inactive", "wired down")
            )
            return round(free / total * 100)

        meminfo = {}
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            key, value, *_ = line.split()
            meminfo[key.rstrip(":")] = int(value)
        available = meminfo.get("MemAvailable", meminfo["MemFree"])
        return round(available / meminfo["MemTotal"] * 100)
    except Exception:
        return None


def uptime_minutes() -> int | None:
    try:
        if sys.platform == "win32":
            get_tick_count = ctypes.windll.kernel32.GetTickCount64
            get_tick_count.restype = ctypes.c_ulonglong
            return get_tick_count() // 60_000
        if sys.platform == "darwin":
            boot = re.search(r"\bsec = (\d+)", _command_output("sysctl", "-n", "kern.boottime"))
            return int((time.time() - int(boot.group(1))) // 60) if boot else None
        return int(float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0]) // 60)
    except Exception:
        return None


def thermal_value() -> str | float:
    """CPU temperature on Linux, thermal level on Intel Macs, otherwise "unknown"."""
    for candidate in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            raw_value = float(Path(candidate).read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            continue
        return round(raw_value / 1000 if raw_value > 1000 else raw_value, 1)

    if sys.platform == "darwin":
        try:
            level = _command_output("sysctl", "-n", "machdep.xcpm.cpu_thermal_level").strip()
            return level or "unknown"
        except Exception:
            pass
    return "unknown"
