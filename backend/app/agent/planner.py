import json
import uuid
from app.core.schemas import ExecutionPlan, PlanStep, DSLCommand, RiskLevel
from app.core.config import settings
import httpx


PLANNER_SYSTEM_PROMPT = """You are an execution planner for a web agent system.
Given a user message and context, output a JSON execution plan.

You MUST output valid JSON matching this schema:
{
  "task_id": "string",
  "intent": "string describing user intent",
  "requires_rag": boolean,
  "requires_file_access": boolean,
  "requires_mcp": boolean,
  "requires_office": boolean,
  "requires_model": true,
  "steps": [
    {
      "step_id": "1",
      "type": "command_type",
      "description": "what this step does",
      "dcommand_type": "rag.search | file.read | mcp.call | model.chat | memory.read | memory.write",
      "args": {},
      "risk_level": "low | medium | high | critical",
      "requires_confirmation": boolean
    }
  ],
  "expected_sources": ["memory", "user_upload", "user_ragflow", "internal_ragflow", "mcp", "model_prior"],
  "refusal_allowed": true
}

Available command types: chat, rag.search, file.read, file.write, file.edit, file.delete, file.list, file.search, file.unzip, mcp.call, model.chat, memory.read, memory.write, memory.delete

Rules:
- Always check memory first (memory.read)
- If user uploaded files, include file access steps
- If question needs knowledge base, include rag.search
- Default to model.chat for the final answer
- Mark file operations as high risk requiring confirmation
- Mark mcp.call as high risk requiring confirmation
- Output ONLY the JSON, no other text"""


class Planner:
    async def plan(
        self,
        user_message: str,
        user_id: str,
        conversation_id: str,
        has_files: bool = False,
        has_ragflow: bool = False,
        model_id: str = None,
        db_session=None,
    ) -> ExecutionPlan:
        task_id = str(uuid.uuid4())[:12]

        steps = []
        step_num = 0

        # Step 1: Always read memory first
        step_num += 1
        steps.append(PlanStep(
            step_id=str(step_num),
            type="memory.read",
            description="Read long-term memory for context",
            dsl_command=DSLCommand(
                command_type="memory.read",
                args={"user_id": user_id, "query": user_message[:200]},
            ),
            risk_level="low",
            requires_confirmation=False,
        ))

        # Step 2: If files exist, plan file access
        if has_files:
            step_num += 1
            steps.append(PlanStep(
                step_id=str(step_num),
                type="file.read",
                description="Read uploaded files for context",
                dsl_command=DSLCommand(
                    command_type="file.read",
                    args={"user_id": user_id},
                ),
                risk_level="high",
                requires_confirmation=True,
            ))

        # Step 3: If RAGFlow enabled, search knowledge base
        if has_ragflow:
            step_num += 1
            steps.append(PlanStep(
                step_id=str(step_num),
                type="rag.search",
                description="Search RAGFlow knowledge base",
                dsl_command=DSLCommand(
                    command_type="rag.search",
                    args={"query": user_message, "scope": "user_kb"},
                ),
                risk_level="medium",
                requires_confirmation=False,
            ))

        # Step 4: Generate model response
        step_num += 1
        steps.append(PlanStep(
            step_id=str(step_num),
            type="model.chat",
            description="Generate response using model",
            dsl_command=DSLCommand(
                command_type="model.chat",
                args={"message": user_message},
            ),
            risk_level="low",
            requires_confirmation=False,
        ))

        return ExecutionPlan(
            task_id=task_id,
            intent=user_message[:200],
            user_id=user_id,
            requires_rag=has_ragflow,
            requires_file_access=has_files,
            requires_mcp=False,
            requires_model=True,
            steps=steps,
            expected_sources=["memory", "user_ragflow", "model_prior"],
            refusal_allowed=True,
        )


planner = Planner()
