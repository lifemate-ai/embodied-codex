"""Set up embodied-codex in one go. Safe to run again.

    uv run scripts/setup.py [server ...]

`uv run` first installs every package of the workspace into .venv. This script then
writes .codex/config.toml with the servers that need no hardware or credentials
enabled, downloads the memory embedding model, and starts each enabled server once.
Name more servers (e.g. `wifi-eyes voice`) to enable them too and get their .env files.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLACEHOLDER = "/path/to/embodied-codex"
DEFAULT_SERVERS = ("memory", "sociality", "latent-loop", "recursive-context", "system-temperature")


def enable(config: str, servers: list[str]) -> str:
    """Turn on servers in a config text, leaving everything else as it is."""
    for name in servers:
        section = re.compile(
            rf"^(\[mcp_servers\.{re.escape(name)}\][^\n]*\n(?:(?!\[).*\n)*?enabled[ \t]*=[ \t]*)false\b",
            re.MULTILINE,
        )
        config = section.sub(r"\g<1>true", config)
        server = tomllib.loads(config).get("mcp_servers", {}).get(name)
        if server is None:
            raise SystemExit(
                f"error: .codex/config.toml has no [mcp_servers.{name}] section. "
                "Copy it from .codex/config.toml.example and run this again."
            )
        if not server.get("enabled", True):
            raise SystemExit(f"error: set enabled = true for {name} in .codex/config.toml by hand.")
    return config


def write_config(root: Path, extra: list[str]) -> dict[str, dict]:
    """Create or update .codex/config.toml and return the servers enabled in it."""
    template = (root / ".codex" / "config.toml.example").read_text(encoding="utf-8")
    path = root / ".codex" / "config.toml"
    if path.exists():
        before = path.read_text(encoding="utf-8")
        after = enable(before, extra)
        print("Updated" if after != before else "Kept your existing", path)
    else:
        before = None
        after = enable(
            template.replace(PLACEHOLDER, root.as_posix()),
            list(dict.fromkeys([*DEFAULT_SERVERS, *extra])),
        )
        print("Created", path)
    servers = tomllib.loads(after).get("mcp_servers", {})
    if after != before:
        path.write_text(after, encoding="utf-8")
    return {name: server for name, server in servers.items() if server.get("enabled", True)}


def create_env_files(root: Path, servers: list[str]) -> list[Path]:
    """Copy .env.example to .env for the given servers, never touching an existing .env."""
    template = tomllib.loads((root / ".codex" / "config.toml.example").read_text(encoding="utf-8"))
    created = []
    for name in servers:
        args = template["mcp_servers"][name]["args"]
        package = root / Path(args[args.index("--directory") + 1]).name
        example, env = package / ".env.example", package / ".env"
        if example.exists() and not env.exists():
            shutil.copyfile(example, env)
            env.chmod(0o600)
            created.append(env)
    return created


def download_embedding_model() -> bool:
    from memory_mcp.config import MemoryConfig
    from memory_mcp.embedding import E5EmbeddingFunction

    model = MemoryConfig.from_env().embedding_model
    print(f"Preparing the memory embedding model {model} (about 1 GB the first time) ...", flush=True)
    try:
        E5EmbeddingFunction(model)(["ready"])
    except Exception as error:  # noqa: BLE001
        print(f"FAIL embedding model: {error}", flush=True)
        return False
    return True


def main() -> int:
    template = tomllib.loads((ROOT / ".codex" / "config.toml.example").read_text(encoding="utf-8"))
    known = template["mcp_servers"]
    parser = argparse.ArgumentParser(
        description="Set up embodied-codex in one go. Safe to run again.",
        epilog=f"Enabled by default: {', '.join(DEFAULT_SERVERS)}",
    )
    parser.add_argument("servers", nargs="*", metavar="server", help=f"also enable: {', '.join(known)}")
    parser.add_argument(
        "--skip-model-download",
        action="store_true",
        help="let memory download its embedding model on first use instead",
    )
    args = parser.parse_args()
    if unknown := [name for name in args.servers if name not in known]:
        parser.error(f"unknown server: {', '.join(unknown)} (choose from {', '.join(known)})")

    enabled = write_config(ROOT, args.servers)
    env_files = create_env_files(ROOT, args.servers)

    ok = True
    if "memory" in enabled and not args.skip_model_download:
        ok = download_embedding_model()
    if checked := [name for name in enabled if name in known]:
        print("Starting each enabled server once ...", flush=True)
        smoke = [sys.executable, str(ROOT / "scripts" / "mcp_smoke.py"), *checked]
        ok = subprocess.run(smoke, cwd=ROOT, check=False).returncode == 0 and ok

    if not ok:
        print("\nSetup did not finish. Fix the FAIL lines above, then run the same command again.")
        return 1
    print("\nSetup complete.")
    for env in env_files:
        print(f"- Fill in your credentials: {env}")
    if "wifi-eyes" in enabled and not shutil.which("ffmpeg"):
        print("- Install ffmpeg: wifi-eyes needs it to see and hear.")
    if not shutil.which("codex"):
        print("- Install Codex CLI: https://developers.openai.com/codex/cli")
    print(f"- Run `codex` in {ROOT} and trust the project when asked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
