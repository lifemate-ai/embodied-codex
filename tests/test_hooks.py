"""Run the Codex hooks and automation scripts for real on the current OS."""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / ".codex" / "hooks"
sys.path.insert(0, str(HOOKS))

import body_state  # noqa: E402
import continuity_daemon  # noqa: E402


def _bash() -> str | None:
    if sys.platform != "win32":
        return shutil.which("bash")
    # `bash` on PATH can be the WSL launcher, so locate Git Bash through git.
    git = shutil.which("git")
    candidate = Path(git).resolve().parents[1] / "bin" / "bash.exe" if git else None
    return str(candidate) if candidate and candidate.is_file() else None


BASH = _bash()


@pytest.fixture
def env(tmp_path: Path) -> dict[str, str]:
    return {
        **os.environ,
        "CODEX_ENV_FILE": str(tmp_path / "missing.env"),
        "CODEX_INTEROCEPTION_STATE_FILE": str(tmp_path / "interoception.json"),
        "CODEX_COMPANION_BIOMETRICS_PATH": str(tmp_path / "biometrics.json"),
        "CODEX_CONTINUITY_STATE_PATH": str(tmp_path / "continuity" / "self_state.json"),
        "CODEX_CONTINUITY_EVENT_LOG_PATH": str(tmp_path / "continuity" / "events.jsonl"),
        "GARMINTOKENS": str(tmp_path / "no-garmin"),
    }


def _run(command: list[str], env: dict[str, str]) -> str:
    result = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        input=b'{"prompt": "hello"}',
        capture_output=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    return result.stdout.decode("utf-8")


def _prompt_context(env: dict[str, str]) -> str:
    config = json.loads((ROOT / ".codex" / "hooks.json").read_text(encoding="utf-8"))
    command = config["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
    return json.loads(_run(shlex.split(command), env))["hookSpecificOutput"]["additionalContext"]


def test_body_state_is_readable_on_this_os() -> None:
    assert 0 <= body_state.arousal_pct() <= 100
    assert 0 < body_state.mem_free_pct() <= 100
    assert body_state.uptime_minutes() >= 0
    assert body_state.SHARED_TEMP_DIR.is_dir()


def test_prompt_hook_without_heartbeat(env: dict[str, str]) -> None:
    context = _prompt_context(env)

    assert "(prompt-time snapshot)" in context
    assert "mem_free=" in context
    assert "uptime=" in context


def test_heartbeat_feeds_prompt_hook(env: dict[str, str]) -> None:
    for _ in range(2):
        _run([sys.executable, str(HOOKS / "heartbeat_daemon.py")], env)

    assert "heartbeats=2" in _prompt_context(env)


@pytest.mark.skipif(shutil.which("bun") is None, reason="bun is not installed")
def test_continuity_tick_feeds_prompt_hook(env: dict[str, str]) -> None:
    _run([sys.executable, str(HOOKS / "heartbeat_daemon.py")], env)
    _run([sys.executable, str(HOOKS / "continuity_daemon.py")], env)

    assert Path(env["CODEX_CONTINUITY_STATE_PATH"]).is_file()
    assert "[continuity]" in _prompt_context(env)


def test_load_env_matches_shell_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("PLAIN", "DOUBLE", "SINGLE", "TILDE"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("BASE", "base")
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment\n"
        "PLAIN=日本語 # trailing\n"
        'export DOUBLE="${BASE}/x # kept"\n'
        "SINGLE='$BASE'\n"
        "TILDE=~/tokens\n",
        encoding="utf-8",
    )

    continuity_daemon.load_env(env_file)

    assert os.environ["PLAIN"] == "日本語"
    assert os.environ["DOUBLE"] == "base/x # kept"
    assert os.environ["SINGLE"] == "$BASE"
    assert Path(os.environ["TILDE"]) == Path.home() / "tokens"


@pytest.mark.skipif(BASH is None, reason="bash is not installed")
def test_shell_wrappers(env: dict[str, str]) -> None:
    _run([BASH, ".codex/hooks/heartbeat-daemon.sh"], env)
    _run([BASH, ".codex/hooks/continuity-daemon.sh"], env)

    assert Path(env["CODEX_INTEROCEPTION_STATE_FILE"]).is_file()


@pytest.mark.skipif(
    BASH is None or shutil.which("bun") is None, reason="bash and bun are required"
)
@pytest.mark.parametrize("script", ["autonomous-action.sh", "autonomous-action.sample.sh"])
def test_autonomous_action_dry_run(script: str, env: dict[str, str]) -> None:
    output = _run([BASH, script, "--dry-run", "--date", "2026-02-20 19:00"], env)

    assert "[HOUR=19 MINUTE=0]" in output
    assert "自律行動タイム" in output
    if script == "autonomous-action.sh":
        assert "## Continuity" in output
        assert "- preferences: light=dim proximity=present voice=soft\n" in output.replace(
            "\r\n", "\n"
        )


@pytest.mark.skipif(BASH is None, reason="bash is not installed")
def test_hearing_hook_drains_buffer(tmp_path: Path, env: dict[str, str]) -> None:
    entry = {"ts": "2026-01-01T12:00:00+09:00", "text": "こんにちは", "no_speech_prob": 0.1}
    buffer = tmp_path / "hearing_buffer.jsonl"
    buffer.write_text(json.dumps(entry, ensure_ascii=False) + "\n", encoding="utf-8")
    (tmp_path / "hearing-daemon.pid").write_text(str(os.getpid()), encoding="utf-8")
    env["HEARING_DIR"] = tmp_path.as_posix()

    assert "こんにちは" in _run([BASH, ".claude/hooks/hearing-hook.sh"], env)
    assert not buffer.exists() or not buffer.read_text(encoding="utf-8")
