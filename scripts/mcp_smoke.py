"""Start every MCP server (.codex/config.toml.example and hearing) and complete a handshake.

Usage: uv run --no-project --python 3.12 python scripts/mcp_smoke.py [server ...]
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SECONDS = 180

# Placeholders for servers that refuse to start unconfigured. Nothing connects to them.
DUMMY_ENV = {
    "TAPO_CAMERA_HOST": "127.0.0.1",
    "TAPO_USERNAME": "smoke",
    "TAPO_PASSWORD": "smoke",
    "ROOM_ACTUATOR_BACKEND": "home_assistant",
    "HOME_ASSISTANT_URL": "http://127.0.0.1:9",
    "HOME_ASSISTANT_TOKEN": "smoke",
    "VOICEVOX_URL": "http://127.0.0.1:9",
}

REQUESTS = (
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "mcp-smoke", "version": "1"},
        },
    },
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
)


def load_servers() -> dict[str, list[str]]:
    text = (ROOT / ".codex" / "config.toml.example").read_text(encoding="utf-8")
    config = tomllib.loads(text.replace("/path/to/embodied-codex", ROOT.as_posix()))
    servers = {
        name: [server["command"], *server["args"]]
        for name, server in config["mcp_servers"].items()
    }
    servers["hearing"] = ["uv", "--directory", str(ROOT / "hearing"), "run", "hearing-mcp"]
    return servers


def list_tools(command: list[str], home: str) -> list[str]:
    env = {
        **os.environ,
        **DUMMY_ENV,
        "MEMORY_DB_PATH": str(Path(home) / "memory.db"),
        "SOCIAL_DB_PATH": str(Path(home) / "social.db"),
        "LATENT_LOOP_DB_PATH": str(Path(home) / "latent_loop.db"),
        "RECURSIVE_CONTEXT_DB_PATH": str(Path(home) / "recursive_context.db"),
    }
    with tempfile.TemporaryFile() as stderr:
        proc = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, env=env
        )
        timer = threading.Timer(TIMEOUT_SECONDS, proc.kill)
        timer.start()
        try:
            for request in REQUESTS:
                proc.stdin.write(json.dumps(request).encode() + b"\n")
            proc.stdin.flush()
            for line in proc.stdout:
                message = json.loads(line)
                if message.get("id") == 1 and not message["result"].get("instructions"):
                    raise RuntimeError("server does not describe itself (no instructions)")
                if message.get("id") == 2:
                    return [tool["name"] for tool in message["result"]["tools"]]
            stderr.seek(0)
            log = stderr.read().decode("utf-8", "replace")[-3000:]
            raise RuntimeError(f"server exited before listing its tools\n{log}")
        finally:
            timer.cancel()
            try:
                proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def main() -> int:
    servers = load_servers()
    failed = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        for name in sys.argv[1:] or servers:
            try:
                tools = list_tools(servers[name], home)
                print(f"ok   {name}: {len(tools)} tools", flush=True)
            except Exception as error:  # noqa: BLE001
                failed.append(name)
                print(f"FAIL {name}: {error}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
