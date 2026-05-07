OFFICE_PROFILES = {
    "microsoft_workiq": {
        "name": "microsoft_workiq",
        "command": "npx",
        "args": ["-y", "@microsoft/workiq", "mcp"],
        "env": {},
        "enabled": False,
        "risk_profile": "high",
        "notes": "Requires Microsoft 365 Copilot license and admin authorization.",
    },
    "generic_office": {
        "name": "generic_office",
        "command": "",
        "args": [],
        "env": {},
        "enabled": False,
        "risk_profile": "medium",
        "notes": "Placeholder for custom office MCP integration.",
    },
}


def get_office_profile(profile_name: str) -> dict | None:
    return OFFICE_PROFILES.get(profile_name)
