"""Check the config and .env files that scripts/setup.py writes."""

from __future__ import annotations

import shutil
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import setup


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    root = tmp_path / "my checkout"
    (root / ".codex").mkdir(parents=True)
    shutil.copy(ROOT / ".codex" / "config.toml.example", root / ".codex")
    (root / "voice-mcp").mkdir()
    shutil.copy(ROOT / "voice-mcp" / ".env.example", root / "voice-mcp")
    return root


def test_new_config_enables_defaults_and_requested_servers(checkout: Path) -> None:
    enabled = setup.write_config(checkout, ["voice"])

    assert set(enabled) == {*setup.DEFAULT_SERVERS, "voice"}
    text = (checkout / ".codex" / "config.toml").read_text(encoding="utf-8")
    assert setup.PLACEHOLDER not in text
    voice = tomllib.loads(text)["mcp_servers"]["voice"]
    assert voice["args"][1] == f"{checkout.as_posix()}/voice-mcp"


def test_existing_config_keeps_its_settings(checkout: Path) -> None:
    path = checkout / ".codex" / "config.toml"
    original = '# mine\n[mcp_servers.memory]\nenabled = false\n\n[mcp_servers.voice]\ncommand = "uv"\nenabled = false\n'
    path.write_text(original, encoding="utf-8")

    assert setup.write_config(checkout, []) == {}
    assert path.read_text(encoding="utf-8") == original

    assert set(setup.write_config(checkout, ["voice"])) == {"voice"}
    text = path.read_text(encoding="utf-8")
    assert text == original[: original.rindex("false")] + "true\n"


def test_missing_section_is_reported_and_leaves_the_file_alone(checkout: Path) -> None:
    path = checkout / ".codex" / "config.toml"
    path.write_text("[mcp_servers.memory]\nenabled = true\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="voice"):
        setup.write_config(checkout, ["voice"])
    assert path.read_text(encoding="utf-8") == "[mcp_servers.memory]\nenabled = true\n"


def test_env_file_is_created_once(checkout: Path) -> None:
    env = checkout / "voice-mcp" / ".env"
    assert setup.create_env_files(checkout, ["voice", "usb-eyes"]) == [env]

    env.write_text("ELEVENLABS_API_KEY=mine\n", encoding="utf-8")
    assert setup.create_env_files(checkout, ["voice"]) == []
    assert env.read_text(encoding="utf-8") == "ELEVENLABS_API_KEY=mine\n"
