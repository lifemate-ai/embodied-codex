# Repository Guidelines

## Overview
This repository contains MCP servers and support scripts that give Codex CLI a lightweight
physical body: eyes, neck, ears, voice, long-term memory, room actuators, and optional
legs. Each server is a package with its own `pyproject.toml` and can be run on its own. All packages
belong to one uv workspace and share the `.venv` and `uv.lock` at the repository root.

## Project Structure & Module Organization
- `usb-eyes-mcp/`: Eyes: USB webcam (`src/usb_eyes_mcp/`).
- `ip-webcam-mcp/`: Eyes: Android IP Webcam (`src/ip_webcam_mcp/`).
- `wifi-eyes-mcp/`: Eyes, neck, and ears: Wi-Fi PTZ camera and listening (`src/wifi_eyes_mcp/`).
- `voice-mcp/`: Voice: unified text-to-speech (`src/voice_mcp/`).
- `memory-mcp/`: Brain: long-term, visual, and episodic memory (`src/memory_mcp/`).
- `sociality-mcp/`: Unified social cognition facade (`src/sociality_mcp/`).
- `x-mcp/`: X integration for mentions, posting, and live topic search (`src/x_mcp/`).
- `latent-loop-mcp/`: Recurrent-style reasoning control (`src/latent_loop_mcp/`).
- `recursive-context-mcp/`: RLM-style large-context inspection and sub-query packetization (`src/recursive_context_mcp/`).
- `system-temperature-mcp/`: Body temperature sensing (`src/system_temperature_mcp/`).
- `legs-mcp/`: Legs: Tuya-compatible robot vacuum (`src/legs_mcp/`).
- `room-actuator-mcp/`: Hands and thermoregulation: room lights and air conditioner (`src/room_actuator_mcp/`).
- `desire-system/`: Drive scheduling and internal desire updates.
- `hearing/`: Event-driven hearing pipeline experiments.
- `.codex/`, `.claude/`: Local assistant hooks and example settings.
- `scripts/`: Continuity, interoception, and support utilities.
- Docs: `README.md`, `README-ja.md`, and `docs/`.

## Build, Test, and Development Commands
Run at the repository root:

- `uv run scripts/setup.py`: Install everything, configure Codex, and check that the servers start.
- `uv sync`: Install all packages and development dependencies. Never run it inside a subproject:
  that removes the other servers' dependencies from the shared `.venv`.
- `uv lock`: Update `uv.lock` after changing any `pyproject.toml`.
- `uv run --project "$PWD" --directory sociality-mcp/packages/<name> pytest -v`: Test a package
  nested in `sociality-mcp`; uv does not find the workspace from inside those directories.

Run from the relevant subproject directory:

- `uv run <server-name>`: Start a server, for example `uv run wifi-eyes-mcp`.
- `uv run pytest -v`: Run tests for that subproject.
- `uv run ruff check .`: Run Ruff where configured.

## Coding Style & Naming Conventions
- Python 3.12 (pinned by the root `.python-version`).
- Use 4-space indentation and `snake_case` for Python modules.
- Keep tests under each package's `tests/` directory and name them `test_*.py`.
- Prefer asyncio for new concurrent code.
- Name MCP servers after the body part they give, and describe the server (`instructions`) and its
  tools as the agent's own body, while naming the real device behind it.
- Keep environment-specific values in `.env` or external config, never in source.

## Testing Guidelines
- Primary frameworks are `pytest` and `pytest-asyncio`.
- Before committing a package change, run its relevant lint and test commands.
- Hardware-dependent code should keep a mockable path so CI can exercise core logic.

## Configuration, Hardware, and WSL2 Notes
- `.env` files are local-only. Commit only `*.example` templates.
- Tapo cameras require a local camera account, not only a TP-Link cloud account.
- `voice-mcp` may need `mpv` or `ffplay` for local playback.
- WSL2 needs `usbipd` for USB webcams, and system temperature sensing does not work there.
- Continuity and autonomous scripts may read from `.env`, `schedule.conf`, `desires.conf`,
  and Codex/Claude hook settings when present.

## Public Repository Policy
- Keep this repository focused on reusable embodiment infrastructure for Codex CLI.
- Do not commit private diaries, personal memories, machine-specific secrets, or generated
  local build artifacts.
- Experimental side projects that do not fit the core embodiment scope should live in their
  own repositories.

## Heartbeat Protocol
When autonomous or scheduled actions run, default to this protocol unless the caller
overrides it.

1. Reconcile available local state before acting.
2. Prefer observation before assumption when a sensor or actuator can answer the question.
3. Record only durable, reusable outputs in tracked files.
4. Leave the workspace in a state that can continue cleanly on the next heartbeat.
5. If nothing useful can be done safely, do nothing rather than fabricate progress.

## Latent Loop Reasoning Protocol

Use `latent-loop-mcp` when a task needs multi-hop reasoning, memory composition, conflicting
evidence handling, social ambiguity resolution, joint attention, or boundary/self-narrative
checks. Do not use it for simple one-shot answers.

Each loop iteration should follow the same block:

1. Read the current loop state.
2. Retrieve only the evidence needed from `memory-mcp`, `sociality-mcp`, or structured facts.
3. Convert reusable evidence into atomic facts when provenance is strong enough.
4. Update 1-5 candidate answers with scores and compact public trace text.
5. Update unresolved subgoals.
6. Commit the iteration to `latent-loop`.
7. Obey the returned decision.

`finalize_loop` should be treated as authoritative for the final answer. It returns the best
iteration, not necessarily the latest one. Never persist or expose raw private chain-of-thought;
keep stored traces compact and inspectable.

## Recursive Context Protocol

Use `recursive-context-mcp` when a task needs a large local context that should not be flattened
into the prompt: repositories, logs, memory exports, observation manifests, paper transcripts, or
evaluation datasets.

Default flow:

1. Register local context roots with `start_session`.
2. Inspect shape with `inspect_context` or `list_context_files`.
3. Search and read bounded slices before drawing conclusions.
4. Save intermediate manifests or notes with `commit_buffer`.
5. Use `prepare_sub_query` when a bounded packet should be handed to another model or agent.
6. Store returned answers with `record_sub_result`.
7. Persist the final compact result with `finalize_session`.

`run_program` is disabled by default and is not a sandbox. Enable it only in trusted local
workflows. Do not persist private chain-of-thought; store explicit slices, public buffers, and
diagnostics only.

## Commit & Pull Request Guidelines
- Use Conventional Commits such as `feat:`, `fix:`, or `docs:`.
- PRs should include a short summary, validation notes, and any hardware assumptions.
- Keep user-specific setup out of committed defaults; use examples and documentation instead.
