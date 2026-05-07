from app.core.schemas import RiskLevel


TOOL_RISK_MAP: dict[str, dict[str, str]] = {
    "filesystem": {
        "read_text_file": "high",
        "list_directory": "high",
        "search_files": "high",
        "write_file": "high",
        "edit_file": "high",
        "move_file": "high",
        "delete_file": "critical",
        "create_directory": "high",
    },
    "microsoft_workiq": {
        "search_emails": "high",
        "read_email": "high",
        "send_email": "critical",
        "delete_email": "critical",
        "search_calendar": "high",
        "create_calendar_event": "critical",
        "update_calendar_event": "critical",
        "delete_calendar_event": "critical",
        "search_files": "high",
        "read_file": "high",
        "upload_file": "critical",
        "delete_file": "critical",
    },
}


class ToolRegistry:
    def get_risk_level(self, server_name: str, tool_name: str) -> str:
        server_key = server_name.lower()
        for key, tools in TOOL_RISK_MAP.items():
            if key in server_key:
                return tools.get(tool_name, "medium")
        return "medium"

    def requires_strong_confirmation(self, server_name: str, tool_name: str) -> bool:
        risk = self.get_risk_level(server_name, tool_name)
        return risk == "critical"

    def get_known_tools(self, server_name: str) -> list[dict]:
        server_key = server_name.lower()
        for key, tools in TOOL_RISK_MAP.items():
            if key in server_key:
                return [
                    {"name": name, "risk_level": risk}
                    for name, risk in tools.items()
                ]
        return []


tool_registry = ToolRegistry()
