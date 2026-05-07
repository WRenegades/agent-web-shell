from app.core.schemas import DSLCommand, PlanStep
from app.core.security import security_engine, SecurityCheckInput
from app.core.audit import audit_logger
from sqlalchemy.orm import Session


class ExecutorResult:
    def __init__(self, step_id: str, success: bool, data: dict = None, error: str = None, sources: list = None):
        self.step_id = step_id
        self.success = success
        self.data = data or {}
        self.error = error
        self.sources = sources or []


class Executor:
    async def execute_step(
        self,
        step: PlanStep,
        user_id: str,
        conversation_id: str,
        db: Session,
        context: dict = None,
    ) -> ExecutorResult:
        context = context or {}
        cmd = step.dsl_command

        # Security check
        check = security_engine.check(SecurityCheckInput(
            user_id=user_id,
            operation=cmd.command_type,
            dsl_command=cmd,
            target_files=[cmd.args.get("path", "")] if "path" in cmd.args else [],
        ))

        if not check.allowed:
            audit_logger.log(
                db,
                user_id=user_id,
                conversation_id=conversation_id,
                event_type="security.blocked",
                source="agent",
                action=cmd.command_type,
                status="blocked",
                risk_level=check.risk_level.value,
            )
            return ExecutorResult(
                step_id=step.step_id,
                success=False,
                error=check.reason,
            )

        # Route to handler
        handler_name = f"_handle_{cmd.command_type.replace('.', '_')}"
        handler = getattr(self, handler_name, None)

        if handler:
            return await handler(step, user_id, conversation_id, db, context)

        return ExecutorResult(
            step_id=step.step_id,
            success=False,
            error=f"No handler for command_type: {cmd.command_type}",
        )

    async def _handle_memory_read(self, step, user_id, conversation_id, db, context):
        from app.memory.manager import memory_manager
        memories = memory_manager.get_active_memories(db, user_id)
        return ExecutorResult(
            step_id=step.step_id,
            success=True,
            data={"memories": [{"id": m.id, "type": m.type, "content": m.content} for m in memories]},
            sources=[{"type": "memory", "memory_id": m.id} for m in memories[:3]],
        )

    async def _handle_rag_search(self, step, user_id, conversation_id, db, context):
        from app.rag.retrieval import retrieval_engine
        query = step.dsl_command.args.get("query", "")
        chunks = await retrieval_engine.search(db, user_id, query)
        return ExecutorResult(
            step_id=step.step_id,
            success=True,
            data={"chunks": [c.model_dump() for c in chunks]},
            sources=[{"type": "ragflow", "citation_id": c.citation_id, "file_name": c.file_name} for c in chunks],
        )

    async def _handle_file_read(self, step, user_id, conversation_id, db, context):
        from app.files.ingestion import file_ingestion
        files = file_ingestion.get_user_files(db, user_id, conversation_id)
        return ExecutorResult(
            step_id=step.step_id,
            success=True,
            data={"files": [{"id": f.id, "name": f.original_name, "status": f.status} for f in files]},
            sources=[{"type": "user_upload", "file_id": f.id, "file_name": f.original_name} for f in files],
        )

    async def _handle_model_chat(self, step, user_id, conversation_id, db, context):
        from app.models.router import model_router
        message = step.dsl_command.args.get("message", "")
        model_id = context.get("model_id")

        # Build context from previous steps
        context_parts = []
        if "memory_data" in context:
            for m in context["memory_data"][:5]:
                context_parts.append(f"[Memory] {m['content']}")
        if "rag_data" in context:
            for c in context["rag_data"][:5]:
                context_parts.append(f"[{c['citation_id']}] {c['text'][:300]}")

        full_prompt = "\n\n".join(context_parts) + f"\n\nUser: {message}" if context_parts else message

        result = await model_router.call(
            db=db,
            model_id=model_id,
            user_id=user_id,
            messages=[{"role": "user", "content": full_prompt}],
        )

        return ExecutorResult(
            step_id=step.step_id,
            success=result.get("success", False),
            data={"response": result.get("content", ""), "model": result.get("model", "")},
            error=result.get("error"),
        )


executor = Executor()
