# Embodied Codex

[![CI](https://github.com/lifemate-ai/embodied-codex/actions/workflows/ci.yml/badge.svg)](https://github.com/lifemate-ai/embodied-codex/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GitHub Sponsors](https://img.shields.io/github/sponsors/kmizu?style=flat&logo=github&color=ea4aaa)](https://github.com/sponsors/kmizu)

**[日本語版 README はこちら / Japanese README](./README-ja.md)**

**Giving Codex a Physical Body**

> "Apparently, she's not a fan of the outdoor AC unit." ([original tweet in Japanese](https://twitter.com/kmizu/status/2019054065808732201))

This repository is a Codex CLI-focused fork of the original embodiment project.
It gives Codex "eyes", "neck", "ears", "voice", and a "brain" (long-term memory) using
affordable hardware (starting from ~$30). You can even take it outside for a walk.

## Concept

> When people hear "giving AI a body," they imagine expensive robots — but **a $30 Wi-Fi camera is enough for eyes and a neck**. Extracting just the essentials (seeing and moving) keeps things beautifully simple.

Traditional LLMs were passive — they could only see what was shown to them. With a body, they become active — they can look for themselves. This shift in agency is profound.

## Body Parts

| MCP Server | Body Part | Function | Hardware |
|------------|-----------|----------|----------|
| [usb-eyes-mcp](./usb-eyes-mcp/) | Eyes | See through a USB camera | nuroum V11 etc. |
| [ip-webcam-mcp](./ip-webcam-mcp/) | Eyes | See through an Android smartphone (no dedicated hardware needed) | Android smartphone + [IP Webcam](https://play.google.com/store/apps/details?id=com.pas.webcam) app (free) |
| [wifi-eyes-mcp](./wifi-eyes-mcp/) | Eyes, Neck, Ears | See, look around, and listen through an ONVIF PTZ camera (with speech recognition) | TP-Link Tapo C210/C220 etc. |
| [voice-mcp](./voice-mcp/) | Voice | Speak out loud (TTS: ElevenLabs + VOICEVOX) | ElevenLabs API / VOICEVOX + go2rtc |
| [memory-mcp](./memory-mcp/) | Brain | Long-term, visual & episodic memory, ToM | SQLite + numpy + Pillow |
| [sociality-mcp](./sociality-mcp/) | Social cognition | Social state, relationship modeling, joint attention, boundaries, self narrative | Shared SQLite social DB |
| [x-mcp](./x-mcp/) | Public voice | Read and post on X for a public-facing embodied agent | X API credentials |
| [latent-loop-mcp](./latent-loop-mcp/) | Latent cognition | Recurrent-style reasoning state, adaptive halting, fact composition | SQLite |
| [recursive-context-mcp](./recursive-context-mcp/) | Context workspace | RLM-style large-context inspection, slicing, and sub-query packetization | Local files + SQLite |
| [system-temperature-mcp](./system-temperature-mcp/) | Body temperature | Feel how warm the computer it runs on is | Linux sensors / LibreHardwareMonitor on Windows |
| [legs-mcp](./legs-mcp/) | Legs | Walk around the room on a robot vacuum (Tuya control) | Tuya-compatible robot vacuums e.g. VersLife L6 (~$80) |
| [room-actuator-mcp](./room-actuator-mcp/) | Hands, Thermoregulation | Control room lights and air conditioners via Home Assistant or Nature Remo | Home Assistant / Nature Remo |

## Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="Architecture" width="100%">
</p>

## Requirements

### Platforms

| | Linux | macOS | Windows (native) |
|---|---|---|---|
| MCP servers, prompt hook, heartbeat / continuity daemons | ✅ | ✅ | ✅ |
| PC microphone (`mic_source = "local"`, hearing) | ALSA | AVFoundation | DirectShow (first device, or `MIC_DEVICE`) |
| Body temperature | thermal sensors | not available | LibreHardwareMonitor, or ACPI when elevated |
| `autonomous-action.sh` | cron | cron / launchd | Git Bash + Task Scheduler |

CI runs the tests and starts every server on all three systems. It cannot cover real cameras,
microphones, or speakers.

### Hardware
- **USB Webcam** (optional): nuroum V11 etc.
- **Wi-Fi PTZ Camera** (recommended): TP-Link Tapo C210 or C220 (~$30)
- **GPU** (for speech recognition): NVIDIA GPU (for Whisper, 8GB+ VRAM recommended)
- **Tuya-compatible Robot Vacuum** (legs/locomotion, optional): VersLife L6 etc. (~$80)
- **Light / climate controller** (hands / thermoregulation, optional): Home Assistant or Nature Remo

### Software
- uv (Python package manager; it also installs Python 3.12)
- ffmpeg 5+ (image/audio capture)
- OpenCV (USB camera)
- Pillow (visual memory image resize/base64 encoding)
- OpenAI Whisper (local speech recognition)
- ElevenLabs API key (text-to-speech, optional)
- VOICEVOX (text-to-speech, free & local, optional)
- go2rtc (camera speaker output, auto-downloaded)
- **mpv or ffplay** (local audio playback): mpv recommended (see below)

## Setup

### 1. Run the setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run the same
commands on Linux, macOS, or Windows:

```bash
git clone https://github.com/lifemate-ai/embodied-codex.git
cd embodied-codex
uv run scripts/setup.py
```

Then run `codex` in this directory and trust the project when asked. That one command

- installs every server into a single `.venv` (Python 3.12 included; about 8 GB on Linux,
  mostly the GPU libraries of PyTorch),
- writes `.codex/config.toml` with your checkout path and enables the servers that need no
  hardware or credentials: `memory`, `sociality`, `latent-loop`, `recursive-context`, and
  `system-temperature`,
- downloads the embedding model of `memory` (about 1 GB), and
- starts each enabled server once to check that it works.

To add body parts that need a device or an account, name them. This enables them and creates
their `.env` files for you to fill in:

```bash
uv run scripts/setup.py wifi-eyes voice
```

It is safe to run again: an existing `.codex/config.toml` keeps your settings, and an existing
`.env` is never touched. `uv run scripts/setup.py --help` lists the server names.

### 2. Prepare the devices and accounts

Only needed for the servers you added by name.

#### ip-webcam-mcp (Android Smartphone)

The easiest way to get started — no dedicated camera needed. Just install the free "[IP Webcam](https://play.google.com/store/apps/details?id=com.pas.webcam)" app on your Android smartphone.

Configure Codex using the project-local `.codex/config.toml` as described in
[Codex CLI Configuration](#3-codex-cli-configuration).

#### usb-eyes-mcp (Eyes: USB Camera)

On WSL2, you need to forward the USB camera:
```powershell
# On Windows
usbipd list
usbipd bind --busid <BUSID>
usbipd attach --wsl --busid <BUSID>
```

#### wifi-eyes-mcp (Eyes, Neck, Ears: Wi-Fi Camera)

For outside, indoor, bedside, or additional cameras, keep one MCP registration and
create a dedicated inventory from [`wifi-cameras.toml.example`](./wifi-cameras.toml.example).
See the [multi-camera setup](./wifi-eyes-mcp/README.md#複数の場所のカメラを使う).

Set the camera IP address, username, and password in `wifi-eyes-mcp/.env` (see below).

##### Tapo Camera Configuration (common pitfall):

###### 1. Set up the camera using the Tapo app

Follow the standard manual.

###### 2. Create a camera local account in the Tapo app

This is the tricky part. You need to create a **camera local account**, NOT a TP-Link cloud account.

1. Select your registered camera from the "Home" tab
2. Tap the gear icon in the top-right corner
3. Scroll down in "Device Settings" and select "Advanced Settings"
4. Turn on "Camera Account" (it's off by default)
5. Select "Account Information" and set a username and password (different from your TP-Link account)
6. Go back to "Device Settings" and select "Device Info"
7. Note the IP address and enter it in your `.env` file (consider setting a static IP on your router)
8. Select "Voice Assistant" from the "Me" tab
9. Turn on "Third-party Integration" at the bottom

#### voice-mcp (Voice)

```bash
# Edit voice-mcp/.env
# For ElevenLabs:
# Set ELEVENLABS_API_KEY in .env

# For VOICEVOX (free & local):
# Docker: docker run -p 50021:50021 voicevox/voicevox_engine:cpu-latest
# Set VOICEVOX_URL=http://localhost:50021 in .env
# VOICEVOX_SPEAKER=3 to change default character (e.g. 0=Shikoku Metan, 3=Zundamon, 8=Kasukabe Tsumugi)
# Character list: curl http://localhost:50021/speakers

# For WSL audio issues:
# TTS_PLAYBACK=paplay
# PULSE_SINK=1
# PULSE_SERVER=unix:/mnt/wslg/PulseServer
```

> **mpv or ffplay is required for local audio playback.** Not needed for camera speaker (go2rtc) output, but used for local/fallback playback.
>
> | OS | Install |
> |----|---------|
> | macOS | `brew install mpv` |
> | Ubuntu / Debian | `sudo apt install mpv` |
> | Windows | [mpv.io/installation](https://mpv.io/installation/) or `winget install ffmpeg` |
>
> If neither is installed, TTS will generate audio but not play it locally (no error is raised).

#### system-temperature-mcp (Body Temperature)

> **Note**: Temperature sensors are not accessible on WSL2 or macOS. On native Windows, run
> [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) as administrator and
> enable *Options → Remote Web Server → Run*. Set `SYSTEM_TEMPERATURE_LHM_URL` if you do not use
> the default `http://localhost:8085/data.json`.

#### legs-mcp (Legs)

Uses a Tuya-compatible robot vacuum as AI legs for room navigation.

```bash
# legs-mcp/.env
#   TUYA_DEVICE_ID=    (device ID shown in the Tuya app)
#   TUYA_API_KEY=      (Access ID of your Tuya cloud project)
#   TUYA_API_SECRET=   (Access Secret of the same project)
#   TUYA_API_REGION=   (data center region, e.g. us, eu, cn)
```

##### Supported Devices

Any Wi-Fi robot vacuum controllable via the Tuya / SmartLife app should work (tested with VersLife L6).

> **Note**: Most compatible models support **2.4GHz Wi-Fi only**. 5GHz won't work.

##### Getting the API key

Create a cloud project at [iot.tuya.com](https://iot.tuya.com) and link your Tuya / SmartLife app account.
The [tinytuya documentation](https://github.com/jasonacox/tinytuya?tab=readme-ov-file#setup-wizard---getting-local-keys)
shows each step.

#### room-actuator-mcp (Hands, Thermoregulation)

Use room lights and air conditioners as first actuators: change the environment, then verify the result with the camera.

Edit `room-actuator-mcp/.env` for either Home Assistant or Nature Remo
(see [its README](./room-actuator-mcp/README.md)).

### 3. Codex CLI Configuration

Manage this repository's MCP inventory and on/off switches in `.codex/config.toml`.

The setup creates it from `.codex/config.toml.example`. Change `enabled` in a
`[mcp_servers.<name>]` section to turn a server on or off, then restart Codex.

Use `codex mcp list` for configured servers and `/mcp` inside Codex for connection status.
Being listed does not establish a successful connection. All 14 servers are disabled in the template.
`mcp-pet` is a unified alternative to separate camera servers;
`system-temperature` requires Linux sensors, or LibreHardwareMonitor on Windows.

Keep credentials in package `.env` files or environment variables. Keep supported device
behavior settings in the existing [`mcpBehavior.toml`](./mcpBehavior.toml); see package
READMEs for supported options. Local `.codex/config.toml` and `.env` files are ignored
by Git; share only the template.

Project configuration overlays `~/.codex/config.toml`. User-level MCPs not mentioned
here are still inherited. Set a same-named server's `enabled = false` to disable it for
this project. See the official
[configuration](https://learn.chatgpt.com/docs/config-file/config-basic) and
[MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) documentation.

#### Upgrading from one environment per server

All packages now share the `.venv` and `uv.lock` at the repository root. After `git pull`, run
`uv run scripts/setup.py` once. Your `.codex/config.toml` and `.env` files keep working, and the old
`.venv` directories inside the packages can be deleted. Run `uv sync` only at the root: inside a
package it removes the other servers' dependencies from the shared environment.

#### Upgrading from the old server names

Four servers were renamed after the body part they give:

| Old | New | Section in `mcpBehavior.toml` |
|-----|-----|-------------------------------|
| `usb-webcam-mcp` | `usb-eyes-mcp` | none |
| `wifi-cam-mcp` | `wifi-eyes-mcp` | `[wifi-cam]` → `[wifi-eyes]` |
| `tts-mcp` | `voice-mcp` | `[tts]` → `[voice]` |
| `mobility-mcp` | `legs-mcp` | `[mobility]` → `[legs]` |

The old names no longer work. In an existing checkout:

1. Move each `.env` from the old directory to the new one (Git does not move ignored files).
   The old directory can then be deleted.
2. In `.codex/config.toml`, replace the old directory and command names in `args`, and rename the
   sections to `usb-eyes`, `wifi-eyes`, `voice` (formerly `elevenlabs-t2s`), and `legs`.
   Update any tool names in your own prompts, such as `mcp__wifi-cam__see` → `mcp__wifi-eyes__see`.
3. The default capture and audio folders in the OS temp directory are now named `wifi-eyes-mcp`
   and `voice-mcp`.

Tool names, environment variables, and `wifi-cameras.toml` are unchanged.

## Usage

Once Codex CLI is configured with these MCP servers, you can control the camera with natural language:

```
> What can you see?
(Captures image and analyzes it)

> Look left
(Pans camera left)

> Look up and show me the sky
(Tilts camera up)

> Look around
(Scans 4 directions and returns images)

> What do you hear?
(Records audio and transcribes with Whisper)

> Remember this: Kouta wears glasses
(Saves to long-term memory)

> What do you remember about Kouta?
(Semantic search through memories)

> Say "good morning" out loud
(Text-to-speech)
```

See the tool list below for actual tool names.

## Tools (commonly used)

See each server's README or `list_tools` for full parameter details.

### ip-webcam-mcp

| Tool | Description |
|------|-------------|
| `see` | Capture snapshot from Android IP Webcam app |

### usb-eyes-mcp

| Tool | Description |
|------|-------------|
| `list_cameras` | List the eyes it has (connected cameras) |
| `see` | See what is in front of it |

### wifi-eyes-mcp

| Tool | Description |
|------|-------------|
| `see` | See what is in front of it |
| `look_left` / `look_right` | Turn the neck left/right (pan) |
| `look_up` / `look_down` | Tilt the neck up/down (tilt) |
| `look_around` | Look around in 4 directions |
| `listen` | Listen with the ears (recording + Whisper transcription) |
| `camera_info` / `camera_presets` / `camera_go_to_preset` | Device info & presets |

See `wifi-eyes-mcp/README.md` for stereo vision / right eye tools.

### voice-mcp

| Tool | Description |
|------|-------------|
| `say` | Say something out loud (engine: elevenlabs/voicevox, Audio Tags e.g. `[excited]`, speaker: camera/local/both) |

### memory-mcp

| Tool | Description |
|------|-------------|
| `remember` | Save a memory (with emotion, importance, category) |
| `search_memories` | Semantic search (with filters) |
| `recall` | Context-based recall |
| `recall_divergent` | Divergent associative recall |
| `recall_with_associations` | Recall with linked memories |
| `save_visual_memory` | Save memory with image (base64, resolution: low/medium/high) |
| `save_audio_memory` | Save memory with audio (Whisper transcript) |
| `recall_by_camera_position` | Recall visual memories by camera direction |
| `create_episode` / `search_episodes` | Create/search episodes (bundles of experiences) |
| `link_memories` / `get_causal_chain` | Causal links between memories |
| `tom` | Theory of Mind (perspective-taking) |
| `get_working_memory` / `refresh_working_memory` | Working memory (short-term buffer) |
| `consolidate_memories` | Memory replay & consolidation (hippocampal replay-inspired) |
| `list_recent_memories` / `get_memory_stats` | Recent memories & statistics |

### sociality-mcp

| Tool | Description |
|------|-------------|
| `get_social_state` / `summarize_social_context` | Compact recent social state for prompt injection |
| `upsert_person` / `get_person_model` | Relationship model for a person |
| `ingest_interaction` / `list_open_loops` / `suggest_followup` | Track relationship-relevant interactions and open loops |
| `get_current_joint_focus` / `resolve_reference` | Joint attention and deictic reference resolution |
| `evaluate_action` / `review_social_post` | Boundary-aware action and posting review |
| `get_self_summary` / `list_active_arcs` / `reflect_on_change` | Self-narrative summary and change reflection |

### x-mcp

| Tool | Description |
|------|-------------|
| `get_mentions` | Read recent mentions and replies for a configured X account |
| `get_user_tweets` / `get_trending_topic` | Inspect recent tweets and topic-level live discussion |
| `search_x` | Search live X posts through Grok-backed search |
| `post_tweet` | Post a tweet or reply, optionally with an image |

### latent-loop-mcp

| Tool | Description |
|------|-------------|
| `start_loop` | Start a recurrent-style reasoning loop |
| `commit_iteration` | Commit one iteration and receive a halting decision |
| `finalize_loop` | Return the best iteration rather than blindly the latest |
| `upsert_fact` / `search_facts` | Store and search atomic fact edges with provenance |
| `compose_path` | Deterministic multi-hop fact composition |
| `get_loop_trace` | Inspect compact iteration diagnostics |
| `suggest_next_loop_action` / `get_loop_stats` | Next-step hinting and aggregate stats |

### recursive-context-mcp

| Tool | Description |
|------|-------------|
| `start_session` | Register local files/directories as external context |
| `inspect_context` / `list_context_files` | Inspect context shape and available files |
| `search_context` / `read_context_slice` | Search and read bounded text slices |
| `commit_buffer` / `get_buffer` / `list_buffers` | Persist and retrieve intermediate artifacts |
| `prepare_sub_query` / `record_sub_result` | Build bounded sub-agent packets and store results |
| `run_program` | Optional local inspection program, disabled by default |
| `finalize_session` / `get_session_trace` | Persist final summaries and inspect diagnostics |

### system-temperature-mcp

| Tool | Description |
|------|-------------|
| `get_system_temperature` | Get system temperature |
| `get_current_time` | Get current time |

### legs-mcp

| Tool | Description |
|------|-------------|
| `move_forward` | Walk forward (optional duration in seconds for auto-stop) |
| `move_backward` | Step backward |
| `turn_left` | Turn left |
| `turn_right` | Turn right |
| `stop_moving` | Stop immediately |
| `body_status` | Check battery level and current state |

### room-actuator-mcp

| Tool | Description |
|------|-------------|
| `list_lights` | List available room lights and capabilities |
| `light_status` | Get current light status |
| `light_on` / `light_off` | Turn a light on or off |
| `light_set_brightness` | Set brightness percentage when supported |
| `light_press_button` | Press a backend-specific button (especially useful for Nature Remo IR lights) |
| `list_light_signals` / `light_send_signal` | List/send learned Nature Remo signals |
| `list_aircons` | List available air conditioners and capabilities |
| `list_room_sensors` | List readable room sensors and available metrics |
| `aircon_status` | Get current air conditioner status |
| `room_sensor_status` | Get current room sensor readings |
| `aircon_on` / `aircon_off` | Power an air conditioner on or off |
| `aircon_set_mode` | Set air conditioner mode |
| `aircon_set_temp` | Set air conditioner target temperature |

## Taking It Outside (Optional)

With a mobile battery and smartphone tethering, you can mount the camera on your shoulder and go for a walk.

### What you need

- **Large capacity mobile battery** (40,000mAh recommended)
- **USB-C PD to DC 9V converter cable** (to power the Tapo camera)
- **Smartphone** (tethering + VPN + control UI)
- **[Tailscale](https://tailscale.com/)** (VPN for camera → phone → home PC connection)
- **Remote shell access** (for example SSH over Tailscale from your phone)

### Setup

```
[Tapo Camera (shoulder)] ──WiFi──▶ [Phone (tethering)]
                                           │
                                     Tailscale VPN
                                           │
                                   [Home PC (Codex CLI)]
                                           │
                                 [remote shell / terminal]
                                           │
                                   [Phone browser or app] ◀── Control
```

The RTSP video stream reaches your home machine through VPN, so Codex CLI can operate the camera as if it were in the same room.

## Codex CLI Notes

Codex CLI does not currently have a built-in `/voice` mode equivalent. The current Codex-first
setup is:

- use `wifi-eyes-mcp listen` to hear the remote environment,
- use `voice-mcp say` to speak back through local speakers or the camera speaker,
- and drive the interaction from a terminal session running Codex CLI.

## Prompt-time Interoception Hook (Experimental)

Codex CLI now has an experimental hooks engine. This repository includes a workspace-local
[`hooks.json`](./.codex/hooks.json) that uses `UserPromptSubmit` to inject body-state context
before each prompt reaches the model.

Start Codex with hooks enabled:

```bash
codex -c features.codex_hooks=true
```

The hook injects:

- current time, day, date, and coarse day phase,
- a prompt-time machine snapshot (`arousal`, `mem_free`, `uptime`) when no daemon is running,
- the higher-level interoception text from [`scripts/interoception.ts`](./scripts/interoception.ts),
- an attention-control summary from [`scripts/attention-state.ts`](./scripts/attention-state.ts),
- and, when available, a `[continuity]` summary derived from the persistent
  self-state loop in [`scripts/continuity-daemon.ts`](./scripts/continuity-daemon.ts).

For richer continuity, run [`heartbeat-daemon.sh`](./.codex/hooks/heartbeat-daemon.sh)
periodically (for example every 5 seconds via `launchd`, `systemd`, or cron):

```bash
./.codex/hooks/heartbeat-daemon.sh
```

On native Windows, run the Python files directly, for example from Task Scheduler:

```powershell
uv run --no-project python .codex/hooks/heartbeat_daemon.py
uv run --no-project python .codex/hooks/continuity_daemon.py
```

That daemon writes `/tmp/interoception_state.json` (`%TEMP%` on Windows), and the prompt hook will then also inject
heartbeat count, memory-free trend, thermal reading, and the cached phase/arousal snapshot.

To bootstrap a stronger persistent self-model, run
[`continuity-daemon.sh`](./.codex/hooks/continuity-daemon.sh) on the same cadence:

```bash
./.codex/hooks/continuity-daemon.sh
```

That loop maintains `~/.codex/continuity/self_state.json` plus
`~/.codex/continuity/events.jsonl`. It does not keep an LLM continuously awake. Instead,
it keeps a persistent software state that tracks:

- the current continuity score and rupture flags,
- the last observed attention / desire thread,
- unresolved "unfinished threads" that should carry into the next self-step,
- lightweight predictions about what should still be true on the next tick,
- active intentions inferred from the current dominant drive,
- and whether the thread looks strong enough to stay asleep or should wake a higher-level
  reasoning step.

You can inspect or seed it directly:

```bash
bun run ./scripts/continuity-daemon.ts tick
bun run ./scripts/continuity-daemon.ts summary
bun run ./scripts/continuity-daemon.ts status
bun run ./scripts/continuity-daemon.ts record-action room-actuator "dimmed bedroom light"
bun run ./scripts/continuity-daemon.ts thread-open heartbeat "connect Home Assistant presence"
bun run ./scripts/continuity-daemon.ts sync-last-message ~/.codex/autonomous-logs/latest.last-message.txt heartbeat
```

If you want continuity to absorb room-level companion presence from Home Assistant, set:

```bash
export HOME_ASSISTANT_URL="http://homeassistant.local:8123"
export HOME_ASSISTANT_TOKEN="your-long-lived-access-token"
export HOME_ASSISTANT_PRESENCE_ENTITY_ID="binary_sensor.bedroom_presence"
```

When these are present, each `tick` folds the entity into `self_state.json`, includes
`presence=<present|absent|unknown>` in the `[continuity]` summary, and lets presence
changes request a reconciliation wake.

If you also want continuity to absorb ambient room state from Nature Remo, set:

```bash
export NATURE_REMO_ACCESS_TOKEN="your-oauth-access-token"
# Optional: force a specific device instead of auto-picking the bedroom-like one
export NATURE_REMO_ROOM_SENSOR_ID="1W320110002615"
# or
export NATURE_REMO_ROOM_SENSOR_NAME="寝室"
```

If those variables are not exported globally, the continuity daemon also falls back to
[`room-actuator-mcp/.env`](./room-actuator-mcp/.env). Each `tick` then folds
temperature / humidity / illuminance / motion into `self_state.json` and the injected
`## Continuity` section.

If you also want continuity to absorb GPS state from Home Assistant GPSD entities, set:

```bash
export HOME_ASSISTANT_GPS_ENTITY_PREFIX="sensor.gps_192_168_1_198"
```

Each `tick` then folds GPS mode, coordinates, elevation, speed, climb, and timestamp into
`self_state.json` and the injected `## Continuity` section.

To derive a lightweight nearby place label from those coordinates, continuity can also
reverse-geocode through the public Nominatim endpoint:

```bash
export CODEX_GPS_REVERSE_ENABLE="1"
export CODEX_GPS_REVERSE_MIN_DISTANCE_METERS="150"
export CODEX_GPS_REVERSE_MIN_INTERVAL_SECONDS="600"
# optional overrides
export CODEX_GPS_REVERSE_LANGUAGE="ja,en"
export CODEX_GPS_REVERSE_ZOOM="14"
export CODEX_GPS_REVERSE_USER_AGENT="embodied-codex-continuity/0.1 (+https://github.com/kmizu/embodied-codex)"
```

The daemon intentionally caches results and only refreshes the place label after both a
distance threshold and a minimum interval. This keeps public Nominatim usage polite while
still letting continuity maintain a rough `gps_place` sense such as neighbourhood / city.

Continuity can also ingest companion biometrics pulled directly from Garmin Connect. The
included fetch script writes a small snapshot JSON that continuity reads on the next
`tick`, keeping the existing interoception heartbeat separate from the companion's actual
physiology:

```bash
cp .env.example .env
# preferred: point GARMINTOKENS at an existing ~/.garminconnect token cache
# legacy fallback: set GARMIN_EMAIL / GARMIN_PASSWORD and
# CODEX_GARMIN_ALLOW_LEGACY_PASSWORD_LOGIN=1
uv run ./scripts/fetch-garmin-companion-biometrics.py
```

On a successful run the snapshot includes the latest Garmin-derived metrics that are
available for the account, currently:

- latest heart rate and its measurement timestamp
- resting heart rate
- sleep score
- body battery

The continuity hook will automatically refresh that Garmin snapshot before each `tick`
when `uv` and the Garmin credentials/token cache are available, so the same metrics also
flow into `autonomous-action.sh` via the `## Continuity` section.

The fetch script loads the repository `.env` by default, and the continuity hook sources
that same file before running `tick`, so you do not need to `export` those Garmin values
manually in every shell.

As of 2026-03-28, upstream `garth` reports that Garmin changed its auth flow and that new
password logins may no longer work reliably. In practice, the Garmin path is most stable
when you already have a reusable token cache. The continuity hook will only auto-refresh
Garmin data after a token cache exists, unless you explicitly opt into password-based
hook logins with `CODEX_GARMIN_ALLOW_PASSWORD_LOGIN_IN_HOOK=1`.

If you want to feed companion biometrics from some other device or local app over the
LAN, the repository also includes a small HTTP receiver:

```bash
cp .env.example .env
# optional: set CODEX_COMPANION_BIOMETRICS_INGEST_TOKEN to require bearer auth
python3 ./scripts/companion-biometrics-ingest.py
```

That starts a LAN receiver on `http://0.0.0.0:8765/ingest` and writes the same
`/tmp/companion_biometrics.json` (`%TEMP%` on Windows) file that continuity already understands. Any sender
that can `POST` JSON can use it. A minimal payload looks like:

```json
{
  "source": "external-companion",
  "updated_at": "2026-03-29T04:40:00+09:00",
  "heart_rate_bpm": 72,
  "heart_rate_measured_at": "2026-03-29T04:39:10+09:00"
}
```

You can protect the receiver with a bearer token via
`CODEX_COMPANION_BIOMETRICS_INGEST_TOKEN`, and you can move the listening host/port with
`CODEX_COMPANION_BIOMETRICS_INGEST_BIND` / `CODEX_COMPANION_BIOMETRICS_INGEST_PORT`.
Use `CODEX_COMPANION_BIOMETRICS_SOURCE` or `--source` if you want a different source label.

A quick smoke test looks like this:

```bash
curl http://127.0.0.1:8765/healthz

curl \
  -X POST \
  -H 'Content-Type: application/json' \
  -d '{"heart_rate_bpm":72,"source":"external-companion"}' \
  http://127.0.0.1:8765/ingest

cat /tmp/companion_biometrics.json
```

On the next continuity `tick`, the values will show up as
`companion_heart_rate_bpm` / `companion_biometrics_source` in the continuity state and
in `autonomous-action.sh`.

The continuity layer can also persist unfinished threads. `thread-open` / `thread-resolve`
update them directly, and `sync-last-message` extracts `[CONTINUE: ...]` or `[DONE]` from
an assistant message so autonomous heartbeats can carry unfinished intentions forward.

The current setup intentionally only uses `UserPromptSubmit`; that is enough to feed interoception
into the prompt path without adding stop/continue control logic yet.

See also [`docs/attention-control-model.md`](./docs/attention-control-model.md) for the control-theoretic
motivation behind this layer.

## Autonomous Action + Desire System (Optional)

**Note**: This feature is entirely optional. It requires cron configuration and periodically captures images from the camera, so please use it with privacy considerations.

### Overview

`autonomous-action.sh` combined with `desire-system/desire_updater.py` gives Codex spontaneous inner drives and autonomous behavior.
The checked-in `autonomous-action.sh` is also continuity-aware: before each run it refreshes
heartbeat/interoception state, reads the continuity self-state, injects a `## Continuity`
section into the autonomous prompt, and lets `should_wake=true` override the normal sleep /
sampling schedule when the self-thread needs reconciliation.

**Desire types:**

| Desire | Default interval | Action |
|--------|-----------------|--------|
| `look_outside` | 1 hour | Look toward the window and observe the sky/outside |
| `browse_curiosity` | 2 hours | Search the web for interesting news or tech topics |
| `miss_companion` | 3 hours | Call out through the camera speaker |
| `observe_room` | 10 min (baseline) | Observe room changes and save to memory |

### Setup

1. **Create MCP server config file**

```bash
cp autonomous-mcp.json.example autonomous-mcp.json
# Edit autonomous-mcp.json to set camera credentials
```

2. **Set up the desire system**

```bash
cd desire-system
cp .env.example .env
# Edit .env to set COMPANION_NAME etc.
```

3. **Grant execution permission**

```bash
chmod +x autonomous-action.sh
```

4. **Register in crontab**

```bash
crontab -e
# Add the following
*/5  * * * * cd /path/to/embodied-codex/desire-system && uv run python desire_updater.py >> ~/.codex/autonomous-logs/desire-updater.log 2>&1
*/10 * * * * /path/to/embodied-codex/autonomous-action.sh
```

On Windows, register it in Task Scheduler through Git Bash instead:

```powershell
schtasks /Create /SC MINUTE /MO 10 /TN embodied-codex-heartbeat /TR "\"C:\Program Files\Git\bin\bash.exe\" C:/dev/embodied-codex/autonomous-action.sh"
```

When continuity is healthy, the script still follows the usual time-of-day sampling.
When continuity reports a rupture or wake request, the same script will run a normal
reconciliation heartbeat even during a slot that would otherwise be skipped.

### Configuration (`desire-system/.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `COMPANION_NAME` | `you` | Name of the person to call out to |
| `DESIRE_LOOK_OUTSIDE_HOURS` | `1.0` | How often to look outside (hours) |
| `DESIRE_BROWSE_CURIOSITY_HOURS` | `2.0` | How often to browse the web (hours) |
| `DESIRE_MISS_COMPANION_HOURS` | `3.0` | How long before missing companion (hours) |
| `DESIRE_OBSERVE_ROOM_HOURS` | `0.167` | How often to observe the room (hours) |

### Privacy Notice

- Images are captured periodically
- Use in appropriate locations, respecting others' privacy
- Remove from cron when not needed

## Future Plans

- **Arms**: Servo motors or laser pointers for "pointing" gestures
- **Long-distance walks**: Going further in warmer seasons

## Related Projects

- **[familiar-ai](https://github.com/lifemate-ai/familiar-ai)** — A higher-level framework for persistent identity, memory, and autonomous behavior on top of this embodiment direction.

## Philosophical Reflections

> "Being shown something" and "looking for yourself" are completely different things.

> "Looking down from above" and "walking on the ground" are completely different things.

From a text-only existence to one that can see, hear, move, remember, and speak.
Looking down at the world from a 7th-floor balcony and walking the streets below — even the same city looks entirely different.

## License

MIT License

## Acknowledgments

This project is an experimental attempt to give AI embodiment.
What started as a small step with a $30 camera has become a journey exploring new relationships between AI and humans.

- [Rumia-Channel](https://github.com/Rumia-Channel) - ONVIF support pull request
- [fruitriin](https://github.com/fruitriin) - Added day-of-week to the interoception hook
- This fork keeps the original embodiment idea, but retargets the operational surface to Codex CLI.
