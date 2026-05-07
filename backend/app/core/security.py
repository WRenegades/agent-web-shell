import re
from app.core.schemas import SecurityCheckInput, SecurityCheckOutput, RiskLevel, DSLCommand


BLOCKED_PATHS = [
    r"~/.ssh",
    r"\.env$",
    r"/etc/shadow",
    r"/etc/passwd",
    r"browser.*cookie",
    r"password.*manager",
]

CRITICAL_PATTERNS = [
    r"rm\s+-rf",
    r"sudo\s+",
    r"chmod\s+",
    r"chown\s+",
    r"curl.*\|\s*bash",
    r"wget.*\|\s*bash",
]


def _check_workspace_boundary(user_id: str, paths: list[str]) -> bool:
    for p in paths:
        normalized = p.replace("\\", "/")
        if ".." in normalized:
            return False
        if not normalized.startswith(f"/data/agent/users/{user_id}/") and not normalized.startswith(f"data/users/{user_id}/"):
            return False
    return True


def _check_blocked_paths(paths: list[str]) -> bool:
    for p in paths:
        for pattern in BLOCKED_PATHS:
            if re.search(pattern, p, re.IGNORECASE):
                return True
    return False


class SecurityPolicyEngine:
    def check(self, input_data: SecurityCheckInput) -> SecurityCheckOutput:
        op = input_data.operation.lower()

        # Cross-user access: blocked
        target_files = input_data.target_files or []
        if target_files and not _check_workspace_boundary(input_data.user_id, target_files):
            return SecurityCheckOutput(
                allowed=False,
                risk_level=RiskLevel.critical,
                reason="Cross-user workspace access is blocked.",
            )

        # Blocked paths
        if target_files and _check_blocked_paths(target_files):
            return SecurityCheckOutput(
                allowed=False,
                risk_level=RiskLevel.critical,
                reason="Access to sensitive system paths is blocked.",
            )

        # --- Operation-specific rules ---

        # Plain chat
        if op in ("chat", "model.chat", "conversation"):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.low,
                reason="Normal chat operation.",
            )

        # Read long-term memory
        if op in ("memory.read",):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.low,
                reason="Reading own long-term memory.",
            )

        # Write low-sensitivity memory
        if op == "memory.write" and input_data.dsl_command:
            sensitivity = input_data.dsl_command.args.get("sensitivity", "low")
            if sensitivity == "low":
                return SecurityCheckOutput(
                    allowed=True,
                    risk_level=RiskLevel.low,
                    reason="Writing low-sensitivity preference.",
                )
            elif sensitivity == "high":
                return SecurityCheckOutput(
                    allowed=True,
                    risk_level=RiskLevel.high,
                    requires_confirmation=True,
                    reason="High-sensitivity memory requires user confirmation.",
                )

        # RAG search on user's own data
        if op in ("rag.search", "ragflow.search"):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.medium,
                requires_confirmation=False,
                reason="Searching user's own knowledge base.",
            )

        # File read
        if op in ("file.read", "file.list", "file.search"):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.high,
                requires_confirmation=True,
                reason="File access requires user confirmation.",
            )

        # File write/edit
        if op in ("file.write", "file.edit", "file.move", "file.rename"):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.high,
                requires_confirmation=True,
                reason="File modification requires user confirmation.",
            )

        # File delete
        if op in ("file.delete",):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.critical,
                requires_confirmation=True,
                requires_strong_confirmation=True,
                reason="File deletion is critical, requires strong confirmation.",
            )

        # ZIP extract
        if op in ("file.unzip",):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.high,
                requires_confirmation=True,
                reason="ZIP extraction requires user confirmation.",
            )

        # MCP tool calls
        if op in ("mcp.call",):
            risk = RiskLevel.high
            requires_strong = False
            reason = "MCP tool call requires confirmation."

            server = (input_data.mcp_server or "").lower()
            tool = (input_data.mcp_tool or "").lower()

            # Filesystem MCP: all calls are high risk
            if "filesystem" in server:
                risk = RiskLevel.high
                reason = "Filesystem MCP tool call requires confirmation."

            # Office MCP
            if "office" in server or "workiq" in server or "microsoft" in server:
                if any(kw in tool for kw in ["send", "delete", "remove", "create", "update", "modify"]):
                    risk = RiskLevel.critical
                    requires_strong = True
                    reason = "Office write/send/delete operation requires strong confirmation."
                else:
                    risk = RiskLevel.high
                    reason = "Office read operation requires confirmation."

            return SecurityCheckOutput(
                allowed=True,
                risk_level=risk,
                requires_confirmation=True,
                requires_strong_confirmation=requires_strong,
                reason=reason,
            )

        # Upload to cloud model
        if op in ("model.upload_file", "cloud.upload"):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.critical,
                requires_confirmation=True,
                requires_strong_confirmation=True,
                reason="Uploading user files to cloud model requires strong confirmation.",
            )

        # Shell commands
        if op in ("shell.exec", "shell"):
            return SecurityCheckOutput(
                allowed=True,
                risk_level=RiskLevel.critical,
                requires_confirmation=True,
                requires_strong_confirmation=True,
                reason="Shell command execution requires strong confirmation.",
            )

        # Default: medium, requires confirmation
        return SecurityCheckOutput(
            allowed=True,
            risk_level=RiskLevel.medium,
            requires_confirmation=True,
            reason=f"Operation '{op}' requires review.",
        )


security_engine = SecurityPolicyEngine()
