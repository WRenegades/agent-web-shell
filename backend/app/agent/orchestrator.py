import json
from sqlalchemy.orm import Session
from app.core.schemas import ExecutionPlan, ConfirmationStatus
from app.core.security import security_engine, SecurityCheckInput
from app.core.audit import audit_logger
from app.core.config import settings
from app.db.models import Confirmation, File as FileModel, RagflowDataset
from app.agent.planner import planner
from app.agent.executor import executor
from app.agent.source_attribution import source_engine


class OrchestratorResult:
    def __init__(self, content: str, sources: list, needs_confirmation: bool = False, confirmation_id: str = None):
        self.content = content
        self.sources = sources
        self.needs_confirmation = needs_confirmation
        self.confirmation_id = confirmation_id


class Orchestrator:
    async def process_message(
        self,
        db: Session,
        user_id: str,
        conversation_id: str,
        user_message: str,
        model_id: str = None,
    ) -> OrchestratorResult:
        # Check what resources are available
        files = db.query(FileModel).filter(
            FileModel.user_id == user_id,
            FileModel.conversation_id == conversation_id,
            FileModel.status.in_(["uploaded", "parsed", "indexed"]),
        ).all()

        datasets = db.query(RagflowDataset).filter(RagflowDataset.user_id == user_id).all()

        # Generate execution plan
        plan = await planner.plan(
            user_message=user_message,
            user_id=user_id,
            conversation_id=conversation_id,
            has_files=len(files) > 0,
            has_ragflow=len(datasets) > 0,
            model_id=model_id,
        )

        # Execute steps
        all_sources = []
        context = {"model_id": model_id}
        high_risk_steps = []

        for step in plan.steps:
            # Security check before execution
            check = security_engine.check(SecurityCheckInput(
                user_id=user_id,
                operation=step.dsl_command.command_type,
                dsl_command=step.dsl_command,
            ))

            if check.requires_confirmation:
                # Create confirmation and pause
                conf = Confirmation(
                    user_id=user_id,
                    conversation_id=conversation_id,
                    task_id=plan.task_id,
                    operation_type=step.dsl_command.command_type,
                    risk_level=check.risk_level.value,
                    proposal_json={
                        "dsl_command": step.dsl_command.model_dump(),
                        "description": step.description,
                        "reason": check.reason,
                    },
                )
                db.add(conf)
                db.commit()
                db.refresh(conf)

                audit_logger.log(
                    db,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    task_id=plan.task_id,
                    event_type="confirmation.requested",
                    source="agent",
                    action=step.dsl_command.command_type,
                    input_summary=f"step={step.step_id}, risk={check.risk_level.value}",
                    risk_level=check.risk_level.value,
                )

                return OrchestratorResult(
                    content=f"操作需要确认：{step.description}\n\n原因：{check.reason}",
                    sources=[],
                    needs_confirmation=True,
                    confirmation_id=conf.id,
                )

            # Execute the step
            result = await executor.execute_step(
                step=step,
                user_id=user_id,
                conversation_id=conversation_id,
                db=db,
                context=context,
            )

            if not result.success:
                if step.type == "model.chat":
                    return OrchestratorResult(
                        content=source_engine.format_refusal(
                            result.error or "模型调用失败",
                            ["模型调用失败"],
                        ),
                        sources=[],
                    )
                continue

            # Collect context for next steps
            if step.type == "memory.read":
                context["memory_data"] = result.data.get("memories", [])
            elif step.type == "rag.search":
                context["rag_data"] = result.data.get("chunks", [])
            elif step.type == "file.read":
                context["file_data"] = result.data.get("files", [])
            elif step.type == "model.chat":
                context["model_response"] = result.data.get("response", "")

            all_sources.extend(result.sources)

        # Build final response
        response = context.get("model_response", "")

        if not response:
            return OrchestratorResult(
                content=source_engine.format_refusal(
                    "未能生成回答",
                    ["记忆", "知识库", "模型"],
                ),
                sources=[],
            )

        # Format with sources
        formatted = source_engine.format_response(response, all_sources)

        # Write to memory (low sensitivity auto-write)
        from app.memory.manager import memory_manager
        memory_manager.auto_classify_and_store(db, user_id, conversation_id, user_message, response)

        audit_logger.log(
            db,
            user_id=user_id,
            conversation_id=conversation_id,
            task_id=plan.task_id,
            event_type="agent.response",
            source="agent",
            action="complete",
            input_summary=user_message[:200],
            output_summary=response[:200],
        )

        return OrchestratorResult(content=formatted, sources=all_sources)


orchestrator = Orchestrator()
