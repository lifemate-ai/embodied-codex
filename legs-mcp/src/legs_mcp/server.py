"""Legs MCP Server - your legs, backed by a robot vacuum. Let AI walk!"""

import asyncio
import logging
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from .config import TuyaCloudConfig, get_max_move_duration
from .vacuum import VacuumLegsController

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


INSTRUCTIONS = (
    "These are your legs, backed by a real robot vacuum. Use them to move your body "
    "around the room: walk, turn, stop, and go back to the dock to rest. They really "
    "move, so look where you are going with your eyes and prefer short durations."
)


class LegsMCPServer:
    """MCP Server that gives AI legs to move around the room."""

    def __init__(self):
        self._server = Server("legs-mcp", instructions=INSTRUCTIONS)
        self._controller: VacuumLegsController | None = None
        self._setup_handlers()

    def _ensure_controller(self) -> VacuumLegsController:
        """Get or create the vacuum controller."""
        if self._controller is None:
            config = TuyaCloudConfig.from_env()
            self._controller = VacuumLegsController(config)
        return self._controller

    def _clamp_duration(self, duration: float | None) -> float | None:
        """Clamp duration to safe range."""
        if duration is None:
            return None
        return max(0.1, min(duration, get_max_move_duration()))

    def _setup_handlers(self) -> None:
        """Set up MCP tool handlers."""

        @self._server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available leg tools."""
            max_dur = get_max_move_duration()
            duration_schema = {
                "type": "number",
                "description": (
                    "How long to move in seconds (default: continuous until stop). "
                    f"Max: {max_dur}s."
                ),
                "minimum": 0.1,
                "maximum": max_dur,
            }
            return [
                Tool(
                    name="move_forward",
                    description=(
                        "Walk forward on your legs. Use this when you want to go "
                        "toward something you see in front of you. Optionally "
                        "specify duration in seconds."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {"duration": duration_schema},
                        "required": [],
                    },
                ),
                Tool(
                    name="move_backward",
                    description=(
                        "Step backward on your legs. Use this to back away from "
                        "something. Optionally specify duration in seconds."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {"duration": duration_schema},
                        "required": [],
                    },
                ),
                Tool(
                    name="turn_left",
                    description=(
                        "Turn your body to the left with your legs. This rotates your entire "
                        "body (not just your head/camera). Optionally specify "
                        "duration in seconds."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {"duration": duration_schema},
                        "required": [],
                    },
                ),
                Tool(
                    name="turn_right",
                    description=(
                        "Turn your body to the right with your legs. This rotates your entire "
                        "body (not just your head/camera). Optionally specify "
                        "duration in seconds."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {"duration": duration_schema},
                        "required": [],
                    },
                ),
                Tool(
                    name="stop_moving",
                    description=(
                        "Stop your legs immediately. Use this to halt "
                        "when you've reached where you want to be."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
                Tool(
                    name="body_status",
                    description=(
                        "Feel how your legs (a robot vacuum) are doing. Shows "
                        "how much energy they have left (battery) and their current state."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
                Tool(
                    name="start_cleaning",
                    description=(
                        "Leave the charging dock and walk around cleaning the floor on "
                        "your own (the robot vacuum's smart cleaning mode)."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
                Tool(
                    name="stop_cleaning",
                    description=(
                        "Stop cleaning and stand ready to walk where you choose. "
                        "Call this after start_cleaning to switch from auto-cleaning to "
                        "moving your legs yourself. After this, move_forward/turn_left etc. "
                        "work without your legs resuming auto-cleaning."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
                Tool(
                    name="return_to_dock",
                    description=(
                        "Walk back to the charging dock to rest your legs (robot vacuum). "
                        "Use this when the battery is low or you are done moving."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": [],
                    },
                ),
            ]

        @self._server.call_tool()
        async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
            """Handle tool calls."""
            controller = self._ensure_controller()

            try:
                if name == "move_forward":
                    duration = self._clamp_duration(arguments.get("duration"))
                    result = await controller.move_forward(duration)

                elif name == "move_backward":
                    duration = self._clamp_duration(arguments.get("duration"))
                    result = await controller.move_backward(duration)

                elif name == "turn_left":
                    duration = self._clamp_duration(arguments.get("duration"))
                    result = await controller.turn_left(duration)

                elif name == "turn_right":
                    duration = self._clamp_duration(arguments.get("duration"))
                    result = await controller.turn_right(duration)

                elif name == "stop_moving":
                    result = await controller.stop()

                elif name == "body_status":
                    status = await controller.get_status()
                    result = f"Device status: {status}"

                elif name == "start_cleaning":
                    result = await controller.start_cleaning()

                elif name == "stop_cleaning":
                    result = await controller.stop_cleaning()

                elif name == "return_to_dock":
                    result = await controller.return_to_dock()

                else:
                    result = f"Unknown tool: {name}"

            except Exception as e:
                logger.error("Tool %s failed: %s", name, e)
                result = f"Error: {e}"

            return [TextContent(type="text", text=result)]

    async def run(self) -> None:
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            try:
                await self._server.run(
                    read_stream,
                    write_stream,
                    self._server.create_initialization_options(),
                )
            finally:
                if self._controller:
                    self._controller.disconnect()


def main():
    """Entry point."""
    try:
        import jurigged
        jurigged.watch(pattern="src/**/*.py", logger=None)
    except ImportError:
        pass
    server = LegsMCPServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
