"""Stop the hearing worker together with the ffmpeg process it owns."""

from __future__ import annotations

import asyncio
import os
import signal
import sys


async def _kill_windows_tree(pid: int) -> None:
    # Windows has no process groups to signal, and terminating only the worker
    # would leave ffmpeg holding the microphone.
    killer = await asyncio.create_subprocess_exec(
        "taskkill", "/PID", str(pid), "/T", "/F",
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await killer.wait()


def _signal_group(pid: int, sig: int) -> None:
    try:
        os.killpg(pid, sig)
    except (ProcessLookupError, PermissionError):
        pass


async def stop_worker(proc: asyncio.subprocess.Process, timeout: float = 10.0) -> None:
    """Stop a worker started with ``start_new_session=True`` and its children."""
    if proc.returncode is not None:
        return

    if sys.platform == "win32":
        await _kill_windows_tree(proc.pid)
    else:
        _signal_group(proc.pid, signal.SIGTERM)

    try:
        await asyncio.wait_for(proc.wait(), timeout=timeout)
    except asyncio.TimeoutError:
        if sys.platform == "win32":
            proc.kill()
        else:
            _signal_group(proc.pid, signal.SIGKILL)
        try:
            await asyncio.wait_for(proc.wait(), timeout=5.0)
        except asyncio.TimeoutError:
            pass
