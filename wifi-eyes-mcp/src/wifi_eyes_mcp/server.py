"""WiFi Eyes MCP Server - your eyes, neck and ears, backed by a Wi-Fi PTZ camera."""

import asyncio
import json
import logging
import os
import shutil
import subprocess
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    ImageContent,
    TextContent,
    Tool,
)

from ._behavior import get_behavior
from .camera import AudioResult, CaptureResult, MoveResult, TapoCamera
from .config import CameraInventory, ServerConfig, load_camera_inventory

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


INSTRUCTIONS = (
    "These are your eyes, neck and ears, backed by a Wi-Fi pan/tilt camera with a "
    "microphone. See with your eyes, turn your neck to look somewhere else, and listen "
    "with your ears. When you wonder what is around you, look or listen for yourself. You "
    "may have several eyes in different places; camera_list shows them."
)


class CameraSelectionError(ValueError):
    """A safe user-facing camera selection error, without transport details."""


class WifiEyesMCPServer:
    """MCP Server that gives AI eyes, a neck and ears."""

    def __init__(self):
        self._server = Server("wifi-eyes-mcp", instructions=INSTRUCTIONS)
        self._camera: TapoCamera | None = None  # Left/primary camera
        self._camera_right: TapoCamera | None = None  # Right camera (optional)
        self._server_config = ServerConfig.from_env()
        self._has_stereo = False
        self._inventory: CameraInventory | None = None
        self._cameras: dict[str, TapoCamera] = {}
        self._connection_errors: dict[str, str] = {}
        self._continuity_record_script = self._resolve_continuity_record_script()
        self._setup_handlers()

    def _resolve_continuity_record_script(self) -> Path:
        override = os.environ.get("CODEX_CONTINUITY_RECORD_SCRIPT")
        if override:
            return Path(override)
        return Path(__file__).resolve().parents[3] / "scripts" / "continuity-daemon.ts"

    @staticmethod
    def _continuity_record_command(script: Path) -> list[str]:
        """Run .ts recorders through bun; Windows cannot execute shell scripts."""
        if script.suffix == ".ts":
            bun = os.environ.get("BUN_BIN") or shutil.which("bun") or "bun"
            return [bun, "run", str(script)]
        return [str(script)]

    async def _record_continuity_event(self, command: str, detail: str) -> None:
        script = self._continuity_record_script
        if not script.exists():
            return

        normalized = " ".join(detail.split())
        if len(normalized) > 240:
            normalized = f"{normalized[:237]}..."

        process: asyncio.subprocess.Process | None = None
        try:
            process = await asyncio.create_subprocess_exec(
                *self._continuity_record_command(script),
                command,
                "wifi-eyes",
                normalized,
                cwd=script.parent.parent if script.suffix == ".ts" else None,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(process.communicate(), timeout=3)
            if process.returncode != 0:
                logger.warning(
                    "Continuity recorder failed for %s: %s",
                    command,
                    (stderr or b"").decode().strip(),
                )
        except FileNotFoundError:
            logger.warning("Continuity recorder could not be started: %s", script)
        except asyncio.TimeoutError:
            if process is not None:
                process.kill()
                await process.wait()
            logger.warning("Continuity recorder timed out for %s", command)
        except Exception:
            logger.exception("Failed to record continuity event")

    def _capture_detail(self, name: str, result: CaptureResult) -> str:
        file_path = result.file_path or "none"
        return (
            f"{name} timestamp={result.timestamp} "
            f"size={result.width}x{result.height} file={file_path}"
        )

    def _move_detail(self, name: str, result: MoveResult) -> str:
        return (
            f"{name} direction={result.direction.value} degrees={result.degrees} "
            f"success={'yes' if result.success else 'no'}"
        )

    def _audio_detail(self, result: AudioResult) -> str:
        detail = (
            f"listen duration={result.duration}s timestamp={result.timestamp} "
            f"file={result.file_path or 'none'}"
        )
        if result.transcript:
            transcript = " ".join(result.transcript.split())
            if len(transcript) > 80:
                transcript = f"{transcript[:77]}..."
            detail += f" transcript={transcript}"
        return detail

    def _setup_handlers(self) -> None:
        """Set up MCP tool handlers."""

        @self._server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available eye, neck and ear tools."""
            tools = [
                Tool(
                    name="see",
                    description="See what's in front of you right now (using your eyes/camera). Returns the current view as an image. Use this when someone asks you to look at something or when you want to observe your surroundings.",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
                Tool(
                    name="look_left",
                    description="Turn your head/neck to the LEFT to see what's there. Use this when you want to look at something on your left side.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "degrees": {
                                "type": "integer",
                                "description": "How far to turn left (1-90 degrees, default: 30)",
                                "default": 30,
                                "minimum": 1,
                                "maximum": 90,
                            }
                        },
                        "required": [],
                    },
                ),
                Tool(
                    name="look_right",
                    description="Turn your head/neck to the RIGHT to see what's there. Use this when you want to look at something on your right side.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "degrees": {
                                "type": "integer",
                                "description": "How far to turn right (1-90 degrees, default: 30)",
                                "default": 30,
                                "minimum": 1,
                                "maximum": 90,
                            }
                        },
                        "required": [],
                    },
                ),
                Tool(
                    name="look_up",
                    description="Tilt your head UP to see what's above you. Use this when you want to look at the ceiling, sky, or something higher.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "degrees": {
                                "type": "integer",
                                "description": "How far to tilt up (1-90 degrees, default: 20)",
                                "default": 20,
                                "minimum": 1,
                                "maximum": 90,
                            }
                        },
                        "required": [],
                    },
                ),
                Tool(
                    name="look_down",
                    description="Tilt your head DOWN to see what's below you. Use this when you want to look at the floor or something lower.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "degrees": {
                                "type": "integer",
                                "description": "How far to tilt down (1-90 degrees, default: 20)",
                                "default": 20,
                                "minimum": 1,
                                "maximum": 90,
                            }
                        },
                        "required": [],
                    },
                ),
                Tool(
                    name="look_around",
                    description="Look around the room by turning your head to see multiple angles (center, left, right, up). Use this when you want to survey your surroundings or get a full view of the room. Returns multiple images from different angles.",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
                Tool(
                    name="camera_info",
                    description="Check the condition of your eye itself: information about the camera device it is made of.",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
                Tool(
                    name="camera_presets",
                    description="List the directions your neck remembers (saved camera position presets).",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
                Tool(
                    name="camera_go_to_preset",
                    description="Turn your neck to a direction it remembers (a saved camera preset from camera_presets).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "preset_id": {
                                "type": "string",
                                "description": "ID of the remembered direction, from camera_presets",
                            }
                        },
                        "required": ["preset_id"],
                    },
                ),
                Tool(
                    name="listen",
                    description="Listen with your ears (microphone) to hear what's happening around you. Use this when someone asks 'what do you hear?' or when you want to know what sounds are present. Returns transcribed text of what you heard.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "duration": {
                                "type": "number",
                                "description": "How long to listen in seconds (default: 5, max: 30)",
                                "default": 5,
                                "minimum": 1,
                                "maximum": 30,
                            },
                            "transcribe": {
                                "type": "boolean",
                                "description": "If true, transcribe the audio to text using Whisper (default: true)",
                                "default": True,
                            },
                        },
                        "required": [],
                    },
                ),
            ]

            # Add stereo vision tools if right camera is configured
            if self._has_stereo or (self._inventory and len(self._inventory.cameras) >= 2):
                tools.extend(
                    [
                        Tool(
                            name="see_right",
                            description="See with your RIGHT eye only. Use this when you want to check what your right eye sees specifically.",
                            inputSchema={
                                "type": "object",
                                "properties": {},
                                "required": [],
                            },
                        ),
                        Tool(
                            name="see_both",
                            description="See with BOTH eyes simultaneously (stereo vision). Returns two images side by side - left eye and right eye views. Use this for depth perception or comparing the views of your two eyes.",
                            inputSchema={
                                "type": "object",
                                "properties": {},
                                "required": [],
                            },
                        ),
                        Tool(
                            name="right_eye_look_left",
                            description="Turn your RIGHT eye to the left.",
                            inputSchema={
                                "type": "object",
                                "properties": {
                                    "degrees": {
                                        "type": "integer",
                                        "description": "How far to turn (1-90 degrees, default: 30)",
                                        "default": 30,
                                        "minimum": 1,
                                        "maximum": 90,
                                    }
                                },
                                "required": [],
                            },
                        ),
                        Tool(
                            name="right_eye_look_right",
                            description="Turn your RIGHT eye to the right.",
                            inputSchema={
                                "type": "object",
                                "properties": {
                                    "degrees": {
                                        "type": "integer",
                                        "description": "How far to turn (1-90 degrees, default: 30)",
                                        "default": 30,
                                        "minimum": 1,
                                        "maximum": 90,
                                    }
                                },
                                "required": [],
                            },
                        ),
                        Tool(
                            name="right_eye_look_up",
                            description="Tilt your RIGHT eye up.",
                            inputSchema={
                                "type": "object",
                                "properties": {
                                    "degrees": {
                                        "type": "integer",
                                        "description": "How far to tilt (1-90 degrees, default: 20)",
                                        "default": 20,
                                        "minimum": 1,
                                        "maximum": 90,
                                    }
                                },
                                "required": [],
                            },
                        ),
                        Tool(
                            name="right_eye_look_down",
                            description="Tilt your RIGHT eye down.",
                            inputSchema={
                                "type": "object",
                                "properties": {
                                    "degrees": {
                                        "type": "integer",
                                        "description": "How far to tilt (1-90 degrees, default: 20)",
                                        "default": 20,
                                        "minimum": 1,
                                        "maximum": 90,
                                    }
                                },
                                "required": [],
                            },
                        ),
                        Tool(
                            name="both_eyes_look_left",
                            description="Turn BOTH eyes to the left together (synchronized head movement).",
                            inputSchema={
                                "type": "object",
                                "properties": {
                                    "degrees": {
                                        "type": "integer",
                                        "description": "How far to turn (1-90 degrees, default: 30)",
                                        "default": 30,
                                        "minimum": 1,
                                        "maximum": 90,
                                    }
                                },
                                "required": [],
                            },
                        ),
                        Tool(
                            name="both_eyes_look_right",
                            description="Turn BOTH eyes to the right together (synchronized head movement).",
                            inputSchema={
                                "type": "object",
                                "properties": {
                                    "degrees": {
                                        "type": "integer",
                                        "description": "How far to turn (1-90 degrees, default: 30)",
                                        "default": 30,
                                        "minimum": 1,
                                        "maximum": 90,
                                    }
                                },
                                "required": [],
                            },
                        ),
                        Tool(
                            name="both_eyes_look_up",
                            description="Tilt BOTH eyes up together (synchronized head movement).",
                            inputSchema={
                                "type": "object",
                                "properties": {
                                    "degrees": {
                                        "type": "integer",
                                        "description": "How far to tilt (1-90 degrees, default: 20)",
                                        "default": 20,
                                        "minimum": 1,
                                        "maximum": 90,
                                    }
                                },
                                "required": [],
                            },
                        ),
                        Tool(
                            name="both_eyes_look_down",
                            description="Tilt BOTH eyes down together (synchronized head movement).",
                            inputSchema={
                                "type": "object",
                                "properties": {
                                    "degrees": {
                                        "type": "integer",
                                        "description": "How far to tilt (1-90 degrees, default: 20)",
                                        "default": 20,
                                        "minimum": 1,
                                        "maximum": 90,
                                    }
                                },
                                "required": [],
                            },
                        ),
                        Tool(
                            name="get_eye_positions",
                            description="Feel which way each of your eyes is pointing (pan/tilt angles). Use this to check alignment.",
                            inputSchema={
                                "type": "object",
                                "properties": {},
                                "required": [],
                            },
                        ),
                        Tool(
                            name="align_eyes",
                            description="Align both eyes to look at the same direction by adjusting the right eye to match the left eye's position.",
                            inputSchema={
                                "type": "object",
                                "properties": {},
                                "required": [],
                            },
                        ),
                        Tool(
                            name="reset_eye_positions",
                            description="Reset position tracking for both eyes to (0,0). Use this after your eyes (the cameras) were centered by hand.",
                            inputSchema={
                                "type": "object",
                                "properties": {},
                                "required": [],
                            },
                        ),
                    ]
                )

            pair_tools = {
                "see_right",
                "see_both",
                "get_eye_positions",
                "align_eyes",
                "reset_eye_positions",
            }
            for tool in tools:
                if tool.name in pair_tools or "eye" in tool.name:
                    tool.inputSchema["properties"].update(
                        {
                            "left_camera_id": {
                                "type": "string",
                                "description": "Left camera ID; defaults to configured stereo pair",
                            },
                            "right_camera_id": {
                                "type": "string",
                                "description": "Right camera ID; defaults to configured stereo pair",
                            },
                        }
                    )
                else:
                    tool.inputSchema["properties"]["camera_id"] = {
                        "type": "string",
                        "description": "Which eye to use: camera ID from camera_list; omitted uses default_camera",
                    }
                tool.description += " Use camera_list to find which eyes (camera IDs) you have and whether they are connected."
            aliases = {
                "camera_capture": "see",
                "camera_pan_left": "look_left",
                "camera_pan_right": "look_right",
                "camera_tilt_up": "look_up",
                "camera_tilt_down": "look_down",
                "camera_look_around": "look_around",
            }
            for alias, original in aliases.items():
                tool = next(tool for tool in tools if tool.name == original)
                tools.append(
                    Tool(name=alias, description=tool.description, inputSchema=tool.inputSchema)
                )
            tools.append(
                Tool(
                    name="camera_list",
                    description="List the eyes you have in different places (named cameras), which one you use by default, which two form your stereo pair, and whether each is connected. Contains no credentials.",
                    inputSchema={"type": "object", "properties": {}},
                )
            )
            return tools

        @self._server.call_tool()
        async def call_tool(
            name: str, arguments: dict[str, Any]
        ) -> list[TextContent | ImageContent]:
            """Handle tool calls."""
            if name == "camera_list":
                inventory = self._inventory
                return [
                    TextContent(
                        type="text",
                        text=json.dumps(
                            {
                                "default_camera": inventory.default_camera if inventory else None,
                                "stereo_pair": inventory.stereo_pair if inventory else None,
                                "cameras": [
                                    {
                                        "camera_id": camera_id,
                                        "host": config.host,
                                        "connected": camera_id in self._cameras,
                                        "status": (
                                            "connected"
                                            if camera_id in self._cameras
                                            else "offline"
                                            if camera_id in self._connection_errors
                                            else "connecting"
                                        ),
                                        "error": self._connection_errors.get(camera_id),
                                    }
                                    for camera_id, config in (
                                        inventory.cameras.items() if inventory else []
                                    )
                                ],
                            }
                        ),
                    )
                ]
            aliases = {
                "camera_capture": "see",
                "camera_pan_left": "look_left",
                "camera_pan_right": "look_right",
                "camera_tilt_up": "look_up",
                "camera_tilt_down": "look_down",
                "camera_look_around": "look_around",
            }
            name = aliases.get(name, name)
            try:
                is_pair = (
                    name
                    in {
                        "see_right",
                        "see_both",
                        "get_eye_positions",
                        "align_eyes",
                        "reset_eye_positions",
                    }
                    or "eye" in name
                )
                if is_pair:
                    pair = self._inventory.stereo_pair if self._inventory else None
                    left_id = arguments.get("left_camera_id", pair[0] if pair else None)
                    right_id = arguments.get("right_camera_id", pair[1] if pair else None)
                    if left_id is None or right_id is None:
                        raise CameraSelectionError(
                            "Specify left_camera_id and right_camera_id, or configure stereo_pair"
                        )
                    if left_id == right_id:
                        raise CameraSelectionError("Stereo operations require two distinct cameras")
                    camera = self._select_camera(left_id)
                    camera_right = self._select_camera(right_id)
                    identity = f"cameras={left_id},{right_id}"
                else:
                    camera_id = arguments.get("camera_id")
                    camera = self._select_camera(camera_id)
                    camera_right = None
                    identity = f"camera_id={camera_id or self._inventory.default_camera}"

                async def record(command: str, detail: str) -> None:
                    await self._record_continuity_event(command, f"{identity} {detail}")

                match name:
                    case "see":
                        result = await camera.capture_image()
                        await record(
                            "record-observation",
                            self._capture_detail("see", result),
                        )
                        return [
                            ImageContent(
                                type="image",
                                data=result.image_base64,
                                mimeType="image/jpeg",
                            ),
                            TextContent(
                                type="text",
                                text=f"Captured image at {result.timestamp} ({result.width}x{result.height})",
                            ),
                        ]

                    case "look_left":
                        degrees = arguments.get("degrees", 30)
                        result = await camera.pan_left(degrees)
                        await record(
                            "record-action",
                            self._move_detail("look_left", result),
                        )
                        return [TextContent(type="text", text=result.message)]

                    case "look_right":
                        degrees = arguments.get("degrees", 30)
                        result = await camera.pan_right(degrees)
                        await record(
                            "record-action",
                            self._move_detail("look_right", result),
                        )
                        return [TextContent(type="text", text=result.message)]

                    case "look_up":
                        degrees = arguments.get("degrees", 20)
                        result = await camera.tilt_up(degrees)
                        await record(
                            "record-action",
                            self._move_detail("look_up", result),
                        )
                        return [TextContent(type="text", text=result.message)]

                    case "look_down":
                        degrees = arguments.get("degrees", 20)
                        result = await camera.tilt_down(degrees)
                        await record(
                            "record-action",
                            self._move_detail("look_down", result),
                        )
                        return [TextContent(type="text", text=result.message)]

                    case "look_around":
                        captures = await camera.look_around()
                        await record(
                            "record-observation",
                            f"look_around captures={len(captures)} "
                            f"files={','.join((capture.file_path or 'none') for capture in captures)}",
                        )
                        contents: list[TextContent | ImageContent] = []
                        directions = ["Center", "Left", "Right", "Up"]
                        for i, capture in enumerate(captures):
                            direction = directions[i] if i < len(directions) else f"Angle {i}"
                            contents.append(
                                TextContent(type="text", text=f"--- {direction} View ---")
                            )
                            contents.append(
                                ImageContent(
                                    type="image",
                                    data=capture.image_base64,
                                    mimeType="image/jpeg",
                                )
                            )
                        contents.append(
                            TextContent(
                                type="text",
                                text=f"Captured {len(captures)} angles. Camera returned to center position.",
                            )
                        )
                        return contents

                    case "camera_info":
                        info = await camera.get_device_info()
                        return [
                            TextContent(
                                type="text",
                                text=f"Camera Info:\n{json.dumps(info, indent=2)}",
                            )
                        ]

                    case "camera_presets":
                        presets = await camera.get_presets()
                        return [
                            TextContent(
                                type="text",
                                text=f"Camera Presets:\n{json.dumps(presets, indent=2)}",
                            )
                        ]

                    case "camera_go_to_preset":
                        preset_id = arguments.get("preset_id", "")
                        result = await camera.go_to_preset(preset_id)
                        await record(
                            "record-action",
                            f"camera_go_to_preset preset_id={preset_id} "
                            f"success={'yes' if result.success else 'no'}",
                        )
                        return [TextContent(type="text", text=result.message)]

                    case "listen":
                        duration = min(arguments.get("duration", 5), 30)
                        transcribe = arguments.get("transcribe", True)
                        mic_source = get_behavior(
                            "wifi-eyes", "mic_source", self._server_config.mic_source
                        )
                        result = await camera.listen_audio(
                            duration, transcribe, mic_source, self._server_config.mic_device
                        )
                        await record(
                            "record-observation",
                            self._audio_detail(result),
                        )

                        response_text = (
                            f"Recorded {result.duration}s of audio at {result.timestamp}\n"
                        )
                        response_text += f"Audio file: {result.file_path}\n"

                        if result.transcript:
                            response_text += f"\n--- Transcript ---\n{result.transcript}"

                        return [TextContent(type="text", text=response_text)]

                    case "see_right":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        result = await camera_right.capture_image()
                        await record(
                            "record-observation",
                            self._capture_detail("see_right", result),
                        )
                        return [
                            ImageContent(
                                type="image",
                                data=result.image_base64,
                                mimeType="image/jpeg",
                            ),
                            TextContent(
                                type="text",
                                text=f"Right eye captured at {result.timestamp} ({result.width}x{result.height})",
                            ),
                        ]

                    case "see_both":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]

                        # Capture from both cameras concurrently
                        left_task = camera.capture_image()
                        right_task = camera_right.capture_image()
                        left_result, right_result = await asyncio.gather(left_task, right_task)
                        await record(
                            "record-observation",
                            "see_both "
                            f"left={left_result.file_path or 'none'} "
                            f"right={right_result.file_path or 'none'} "
                            f"size={left_result.width}x{left_result.height}",
                        )

                        return [
                            TextContent(type="text", text="--- Left Eye ---"),
                            ImageContent(
                                type="image",
                                data=left_result.image_base64,
                                mimeType="image/jpeg",
                            ),
                            TextContent(type="text", text="--- Right Eye ---"),
                            ImageContent(
                                type="image",
                                data=right_result.image_base64,
                                mimeType="image/jpeg",
                            ),
                            TextContent(
                                type="text",
                                text=f"Stereo capture at {left_result.timestamp} (L: {left_result.width}x{left_result.height}, R: {right_result.width}x{right_result.height})",
                            ),
                        ]

                    case "right_eye_look_left":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        degrees = arguments.get("degrees", 30)
                        result = await camera_right.pan_left(degrees)
                        await record(
                            "record-action",
                            self._move_detail("right_eye_look_left", result),
                        )
                        return [TextContent(type="text", text=f"Right eye: {result.message}")]

                    case "right_eye_look_right":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        degrees = arguments.get("degrees", 30)
                        result = await camera_right.pan_right(degrees)
                        await record(
                            "record-action",
                            self._move_detail("right_eye_look_right", result),
                        )
                        return [TextContent(type="text", text=f"Right eye: {result.message}")]

                    case "right_eye_look_up":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        degrees = arguments.get("degrees", 20)
                        result = await camera_right.tilt_up(degrees)
                        await record(
                            "record-action",
                            self._move_detail("right_eye_look_up", result),
                        )
                        return [TextContent(type="text", text=f"Right eye: {result.message}")]

                    case "right_eye_look_down":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        degrees = arguments.get("degrees", 20)
                        result = await camera_right.tilt_down(degrees)
                        await record(
                            "record-action",
                            self._move_detail("right_eye_look_down", result),
                        )
                        return [TextContent(type="text", text=f"Right eye: {result.message}")]

                    case "both_eyes_look_left":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        degrees = arguments.get("degrees", 30)
                        left_task = camera.pan_left(degrees)
                        right_task = camera_right.pan_left(degrees)
                        await asyncio.gather(left_task, right_task)
                        await record(
                            "record-action",
                            f"both_eyes_look_left degrees={degrees}",
                        )
                        return [
                            TextContent(
                                type="text", text=f"Both eyes moved left by {degrees} degrees"
                            )
                        ]

                    case "both_eyes_look_right":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        degrees = arguments.get("degrees", 30)
                        left_task = camera.pan_right(degrees)
                        right_task = camera_right.pan_right(degrees)
                        await asyncio.gather(left_task, right_task)
                        await record(
                            "record-action",
                            f"both_eyes_look_right degrees={degrees}",
                        )
                        return [
                            TextContent(
                                type="text", text=f"Both eyes moved right by {degrees} degrees"
                            )
                        ]

                    case "both_eyes_look_up":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        degrees = arguments.get("degrees", 20)
                        left_task = camera.tilt_up(degrees)
                        right_task = camera_right.tilt_up(degrees)
                        await asyncio.gather(left_task, right_task)
                        await record(
                            "record-action",
                            f"both_eyes_look_up degrees={degrees}",
                        )
                        return [
                            TextContent(
                                type="text", text=f"Both eyes tilted up by {degrees} degrees"
                            )
                        ]

                    case "both_eyes_look_down":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        degrees = arguments.get("degrees", 20)
                        left_task = camera.tilt_down(degrees)
                        right_task = camera_right.tilt_down(degrees)
                        await asyncio.gather(left_task, right_task)
                        await record(
                            "record-action",
                            f"both_eyes_look_down degrees={degrees}",
                        )
                        return [
                            TextContent(
                                type="text", text=f"Both eyes tilted down by {degrees} degrees"
                            )
                        ]

                    case "get_eye_positions":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        left_pos = camera.get_position()
                        right_pos = camera_right.get_position()
                        return [
                            TextContent(
                                type="text",
                                text=(
                                    f"Left eye:  pan={left_pos.pan:+.0f}deg,"
                                    f" tilt={left_pos.tilt:+.0f}deg\n"
                                    f"Right eye: pan={right_pos.pan:+.0f}deg,"
                                    f" tilt={right_pos.tilt:+.0f}deg\n"
                                    f"Difference:"
                                    f" pan={left_pos.pan - right_pos.pan:+.0f}deg,"
                                    f" tilt={left_pos.tilt - right_pos.tilt:+.0f}deg"
                                ),
                            )
                        ]

                    case "align_eyes":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        left_pos = camera.get_position()
                        right_pos = camera_right.get_position()

                        pan_diff = left_pos.pan - right_pos.pan
                        tilt_diff = left_pos.tilt - right_pos.tilt

                        messages = []
                        if pan_diff > 0:
                            await camera_right.pan_right(pan_diff)
                            messages.append(f"Right eye panned right by {pan_diff}°")
                        elif pan_diff < 0:
                            await camera_right.pan_left(-pan_diff)
                            messages.append(f"Right eye panned left by {-pan_diff}°")

                        if tilt_diff > 0:
                            await camera_right.tilt_up(tilt_diff)
                            messages.append(f"Right eye tilted up by {tilt_diff}°")
                        elif tilt_diff < 0:
                            await camera_right.tilt_down(-tilt_diff)
                            messages.append(f"Right eye tilted down by {-tilt_diff}°")

                        if not messages:
                            return [TextContent(type="text", text="Eyes already aligned!")]

                        await record(
                            "record-action",
                            f"align_eyes adjustments={','.join(messages)}",
                        )
                        return [
                            TextContent(type="text", text="Aligned eyes: " + ", ".join(messages))
                        ]

                    case "reset_eye_positions":
                        if not camera_right:
                            return [
                                TextContent(type="text", text="Error: Right camera not configured")
                            ]
                        camera.reset_position_tracking()
                        camera_right.reset_position_tracking()
                        await record(
                            "record-action",
                            "reset_eye_positions",
                        )
                        return [
                            TextContent(
                                type="text", text="Both eyes position tracking reset to (0, 0)"
                            )
                        ]

                    case _:
                        return [TextContent(type="text", text=f"Unknown tool: {name}")]

            except Exception as e:
                if isinstance(e, CameraSelectionError):
                    message = str(e)
                else:
                    logger.warning("Camera tool %s failed (%s)", name, type(e).__name__)
                    message = "Camera operation failed; check camera connection and configuration"
                return [TextContent(type="text", text=f"Error: {message}")]

        self._list_tools = list_tools
        self._call_tool = call_tool

    def _select_camera(self, camera_id: str | None) -> TapoCamera:
        if self._inventory is None:
            raise CameraSelectionError("Camera inventory not loaded")
        selected = camera_id if camera_id is not None else self._inventory.default_camera
        if not isinstance(selected, str) or selected not in self._inventory.cameras:
            raise CameraSelectionError("Unknown camera ID; use camera_list")
        if selected not in self._cameras:
            if selected not in self._connection_errors:
                raise CameraSelectionError(f"Camera {selected} is connecting; try again shortly")
            raise CameraSelectionError(
                f"Camera {selected} is offline; check connection and restart server"
            )
        return self._cameras[selected]

    async def connect_camera(self) -> None:
        """Connect independently; a failed camera must not stop the MCP server."""
        if self._inventory is None:
            self._inventory = load_camera_inventory()
        semaphore = asyncio.Semaphore(4)

        async def connect_one(camera_id: str, config) -> None:
            camera = TapoCamera(config, str(Path(self._server_config.capture_dir) / camera_id))
            async with semaphore:
                try:
                    await asyncio.wait_for(camera.connect(), timeout=15)
                except asyncio.CancelledError:
                    await camera.disconnect()
                    raise
                except Exception:
                    self._connection_errors[camera_id] = "Connection failed or timed out"
                    logger.warning("Camera %s is offline", camera_id)
                    try:
                        await camera.disconnect()
                    except Exception:
                        logger.warning("Camera %s cleanup failed", camera_id)
                else:
                    self._cameras[camera_id] = camera

        await asyncio.gather(
            *(
                connect_one(camera_id, config)
                for camera_id, config in self._inventory.cameras.items()
            )
        )
        self._camera = self._cameras.get(self._inventory.default_camera)
        pair = self._inventory.stereo_pair
        self._camera_right = self._cameras.get(pair[1]) if pair else None
        self._has_stereo = pair is not None

    async def disconnect_camera(self) -> None:
        """Always attempt to clean up every connected camera."""
        await asyncio.gather(
            *(camera.disconnect() for camera in self._cameras.values()), return_exceptions=True
        )
        self._cameras.clear()
        self._camera = None
        self._camera_right = None
        self._has_stereo = False

    @asynccontextmanager
    async def run_context(self):
        """Context manager for server lifecycle."""
        self._inventory = load_camera_inventory()
        self._connection_task = asyncio.create_task(self.connect_camera())
        try:
            yield
        finally:
            self._connection_task.cancel()
            await asyncio.gather(self._connection_task, return_exceptions=True)
            await self.disconnect_camera()

    async def run(self) -> None:
        """Run the MCP server."""
        async with self.run_context():
            async with stdio_server() as (read_stream, write_stream):
                await self._server.run(
                    read_stream,
                    write_stream,
                    self._server.create_initialization_options(),
                )


def main() -> None:
    """Entry point for the MCP server."""
    try:
        import jurigged

        jurigged.watch(pattern="src/**/*.py", logger=None)
    except ImportError:
        pass
    server = WifiEyesMCPServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
