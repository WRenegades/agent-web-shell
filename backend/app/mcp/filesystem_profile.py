from app.core.config import settings


def get_filesystem_mcp_config(user_id: str) -> dict:
    workspace = str(settings.get_user_workspace(user_id))
    return {
        "name": f"filesystem_{user_id}",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", workspace],
        "env": {},
        "enabled": False,
        "risk_profile": "high",
        "notes": (
            "Filesystem MCP provides read/write access to user workspace. "
            "All operations require user confirmation. "
            "Only the user's own workspace directory is accessible."
        ),
    }


def validate_filesystem_path(user_id: str, path: str) -> tuple[bool, str]:
    import os
    from pathlib import Path

    workspace = settings.get_user_workspace(user_id)
    resolved = Path(path).resolve()
    workspace_resolved = workspace.resolve()

    if not str(resolved).startswith(str(workspace_resolved)):
        return False, "Path is outside user workspace"

    # Check blocked paths
    blocked = [".env", ".ssh", "id_rsa", "id_ed25519"]
    for b in blocked:
        if b in str(resolved):
            return False, f"Access to '{b}' is blocked"

    return True, ""
