import json
import subprocess
from typing import Any
from app.core.config import settings


class MCPClient:
    def __init__(self, name: str, command: str, args: list[str], env: dict = None):
        self.name = name
        self.command = command
        self.args = args
        self.env = env or {}
        self._tools: list[dict] = []

    async def list_tools(self) -> list[dict]:
        return self._tools

    async def call_tool(self, tool_name: str, arguments: dict) -> dict:
        # MCP tool calls via stdio transport
        # For MVP, return a placeholder that indicates the tool would be called
        return {
            "server": self.name,
            "tool": tool_name,
            "arguments": arguments,
            "status": "mcp_not_connected",
            "message": "MCP server not connected. Configure and enable the MCP server to use tools.",
        }


class MCPClientManager:
    def __init__(self):
        self._clients: dict[str, MCPClient] = {}

    def register_server(self, name: str, command: str, args: list[str], env: dict = None):
        self._clients[name] = MCPClient(name, command, args, env)

    def get_client(self, name: str) -> MCPClient | None:
        return self._clients.get(name)

    def list_servers(self) -> list[str]:
        return list(self._clients.keys())

    async def call_tool(self, server_name: str, tool_name: str, arguments: dict) -> dict:
        client = self.get_client(server_name)
        if not client:
            return {"error": f"MCP server '{server_name}' not found"}
        return await client.call_tool(tool_name, arguments)

    def init_default_servers(self, user_id: str = None):
        # Register filesystem MCP for the user
        if user_id:
            workspace = str(settings.get_user_workspace(user_id))
            self.register_server(
                name=f"filesystem_{user_id}",
                command="npx",
                args=["-y", "@modelcontextprotocol/server-filesystem", workspace],
            )


mcp_manager = MCPClientManager()
