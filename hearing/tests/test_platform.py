"""The parts of the hearing pipeline that differ between operating systems."""

import asyncio
import json
import subprocess
import sys

import pytest

from hearing import buffer, worker
from hearing._process import stop_worker
from hearing.config import HEARING_DIR


def test_hearing_dir_exists():
    assert HEARING_DIR.is_dir()


def test_append_to_buffer(monkeypatch, tmp_path):
    target = tmp_path / "buffer.jsonl"
    monkeypatch.setattr(buffer, "BUFFER_FILE", target)

    buffer.append_to_buffer({"text": "こんにちは"})
    buffer.append_to_buffer({"text": "again"})

    lines = target.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["text"] for line in lines] == ["こんにちは", "again"]


@pytest.mark.parametrize(
    ("system", "expected"),
    [
        ("Darwin", ["-f", "avfoundation", "-i", ":0"]),
        ("Linux", ["-f", "alsa", "-i", "default"]),
        ("Windows", ["-f", "dshow", "-i", "audio=Microphone"]),
    ],
)
def test_local_microphone_input(monkeypatch, system, expected):
    monkeypatch.setattr(worker.platform, "system", lambda: system)
    monkeypatch.setenv("MIC_DEVICE", "Microphone")

    command = worker._build_ffmpeg_cmd("local", 5)

    assert command[3:7] == expected


def test_dshow_device_detection(monkeypatch):
    listing = '"Webcam" (video)\n"マイク (Realtek)" (audio)\n'.encode()
    monkeypatch.setattr(
        worker.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args, 1, stderr=listing),
    )

    assert worker._find_dshow_audio_device() == "マイク (Realtek)"


def test_stop_worker_also_stops_its_children():
    """A surviving ffmpeg would keep the microphone open."""
    child = "import time; time.sleep(60)"
    parent = (
        "import subprocess, sys, time\n"
        f"subprocess.Popen([sys.executable, '-c', {child!r}])\n"
        "print('ready', flush=True)\n"
        "time.sleep(60)\n"
    )

    async def scenario():
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-c", parent,
            stdout=asyncio.subprocess.PIPE,
            start_new_session=True,
        )
        assert (await proc.stdout.readline()).strip() == b"ready"
        await stop_worker(proc)
        # The child inherited stdout, so EOF arrives only once it is gone too.
        assert await asyncio.wait_for(proc.stdout.read(), timeout=10) == b""
        assert proc.returncode is not None

    asyncio.run(scenario())
