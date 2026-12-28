"""Tests for MCP server."""

from legs_mcp.server import LegsMCPServer


class TestLegsMCPServer:
    def test_server_creation(self):
        server = LegsMCPServer()
        assert server._server is not None
        assert server._controller is None

    def test_clamp_duration_none(self):
        server = LegsMCPServer()
        assert server._clamp_duration(None) is None

    def test_clamp_duration_normal(self):
        server = LegsMCPServer()
        assert server._clamp_duration(2.0) == 2.0

    def test_clamp_duration_too_small(self):
        server = LegsMCPServer()
        assert server._clamp_duration(0.01) == 0.1

    def test_clamp_duration_too_large(self):
        server = LegsMCPServer()
        result = server._clamp_duration(999.0)
        assert result == 10.0  # MAX_MOVE_DURATION default
