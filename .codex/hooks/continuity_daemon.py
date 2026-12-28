"""Refresh continuity self-state. Intended to be run periodically."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parents[2]


def load_env(path: Path) -> None:
    """Load KEY=VALUE lines, overriding the environment like the shell's `source`."""
    if not path.is_file():
        return
    os.environ.setdefault("HOME", str(Path.home()))
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\s*(?:export\s+)?([A-Za-z_]\w*)=(.*)$", raw_line)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        quoted = re.match(r"""(["'])(.*?)\1""", value)
        if quoted:
            quote, value = quoted.groups()
        else:
            quote, value = "", re.split(r"\s+#", value, maxsplit=1)[0]
        if quote != "'":
            value = re.sub(
                r"\$(?:\{(\w+)\}|(\w+))",
                lambda m: os.environ.get(m.group(1) or m.group(2), ""),
                value,
            )
        if not quote:
            value = os.path.expanduser(value)
        os.environ[key] = value


def garmin_ready() -> bool:
    env = os.environ
    store = Path(
        env.get("GARMINTOKENS") or env.get("GARMIN_TOKENSTORE") or "~/.garminconnect"
    ).expanduser()
    if all((store / name).exists() for name in ("oauth1_token.json", "oauth2_token.json")):
        return True
    return env.get("CODEX_GARMIN_ALLOW_PASSWORD_LOGIN_IN_HOOK") == "1" and bool(
        env.get("GARMIN_EMAIL") and env.get("GARMIN_PASSWORD")
    )


def main() -> int:
    bun = shutil.which("bun")
    if not bun:
        return 0

    load_env(Path(os.environ.get("CODEX_ENV_FILE") or REPO_DIR / ".env"))

    uv = shutil.which("uv")
    fetch_script = REPO_DIR / "scripts" / "fetch-garmin-companion-biometrics.py"
    if uv and fetch_script.is_file() and garmin_ready():
        subprocess.run(
            [uv, "run", str(fetch_script)],
            cwd=REPO_DIR,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    return subprocess.run(
        [bun, "run", "./scripts/continuity-daemon.ts", "tick"],
        cwd=REPO_DIR,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        check=False,
    ).returncode


if __name__ == "__main__":
    sys.exit(main())
