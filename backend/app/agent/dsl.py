from app.core.schemas import DSLCommand, ExecutionPlan, PlanStep
from app.core.security import security_engine, SecurityCheckInput


VALID_COMMAND_TYPES = {
    "chat",
    "rag.search",
    "file.read",
    "file.write",
    "file.edit",
    "file.delete",
    "file.list",
    "file.search",
    "file.unzip",
    "mcp.call",
    "model.chat",
    "memory.read",
    "memory.write",
    "memory.delete",
    "shell.exec",
}


class DSLValidator:
    def validate_command(self, cmd: DSLCommand) -> tuple[bool, str]:
        if cmd.command_type not in VALID_COMMAND_TYPES:
            return False, f"Unknown command_type: {cmd.command_type}"
        return True, ""

    def validate_plan(self, plan: ExecutionPlan) -> list[str]:
        errors = []
        for step in plan.steps:
            valid, err = self.validate_command(step.dsl_command)
            if not err:
                errors.append(f"Step {step.step_id}: {err}")
        return errors


dsl_validator = DSLValidator()
