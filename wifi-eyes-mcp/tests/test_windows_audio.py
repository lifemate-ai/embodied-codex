import asyncio
import base64
import platform
from pathlib import Path

import pytest

from wifi_eyes_mcp.camera import TapoCamera, _find_dshow_audio_device
from wifi_eyes_mcp.config import CameraConfig, ServerConfig


class FakeProcess:
    def __init__(self, stderr=b"", hang=False):
        self.stderr_data = stderr
        self.hang = hang
        self.killed = False

    async def communicate(self):
        return b"", self.stderr_data

    async def wait(self):
        if self.hang and not self.killed:
            await asyncio.sleep(3600)
        return 0

    def kill(self):
        self.killed = True


@pytest.fixture
def camera(tmp_path):
    config = CameraConfig(host="127.0.0.1", username="user", password="pass")
    return TapoCamera(config, capture_dir=str(tmp_path))


@pytest.mark.asyncio
async def test_first_dshow_audio_device_is_found(monkeypatch):
    listing = (
        '[dshow @ 1] "Webcam" (video)\n[dshow @ 1] "マイク (Realtek)" (audio)\n'
    ).encode()

    async def spawn(*args, **kwargs):
        assert "dshow" in args
        return FakeProcess(stderr=listing)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    assert await _find_dshow_audio_device() == "マイク (Realtek)"


@pytest.mark.asyncio
async def test_windows_local_mic_uses_dshow(monkeypatch, camera):
    commands = []

    async def spawn(*args, **kwargs):
        # Inheriting stdin would hand ffmpeg the MCP JSON-RPC pipe.
        assert kwargs["stdin"] == asyncio.subprocess.DEVNULL
        commands.append(args)
        Path(args[-1]).write_bytes(b"RIFF")
        return FakeProcess()

    monkeypatch.setattr(platform, "system", lambda: "Windows")
    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    result = await camera.listen_audio(2.5, mic_source="local", mic_device="Microphone")

    assert commands[0][:3] == ("ffmpeg", "-f", "dshow")
    assert "audio=Microphone" in commands[0]
    assert result.audio_base64 == base64.standard_b64encode(b"RIFF").decode()


@pytest.mark.asyncio
async def test_hung_recorder_is_killed(monkeypatch, camera):
    process = FakeProcess(hang=True)

    async def spawn(*args, **kwargs):
        return process

    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    with pytest.raises(RuntimeError, match="did not finish recording"):
        await camera.listen_audio(-9.9, mic_source="local")
    assert process.killed


def test_server_config_platform_defaults(monkeypatch):
    monkeypatch.delenv("CAPTURE_DIR", raising=False)
    monkeypatch.setenv("MIC_DEVICE", "Microphone")
    config = ServerConfig.from_env()

    assert config.mic_device == "Microphone"
    assert Path(config.capture_dir).parent.is_dir()
