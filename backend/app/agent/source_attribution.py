from app.core.schemas import RagflowChunkOut


class SourceAttributionEngine:
    def build_sources_text(self, sources: list[dict]) -> str:
        if not sources:
            return "模型通用知识：用于解释通用概念"

        lines = []
        for s in sources:
            stype = s.get("type", "")
            if stype == "memory":
                lines.append(f"- 长期记忆：memory_id={s.get('memory_id', '')}")
            elif stype == "user_upload":
                lines.append(f"- 用户上传文件：{s.get('file_name', '')}")
            elif stype == "ragflow":
                lines.append(f"- [{s.get('citation_id', '')}] 知识库：{s.get('file_name', '')}")
            elif stype == "mcp":
                lines.append(f"- MCP 工具：{s.get('tool', '')}")
            elif stype == "model_prior":
                lines.append("- 模型通用知识")
            else:
                lines.append(f"- {stype}")

        return "\n".join(lines) if lines else "模型通用知识：用于解释通用概念"

    def format_response(self, content: str, sources: list[dict]) -> str:
        sources_text = self.build_sources_text(sources)
        return f"{content}\n\n---\n数据来源：\n{sources_text}"

    def format_refusal(self, reason: str, checked_sources: list[str]) -> str:
        source_lines = []
        for s in checked_sources:
            source_lines.append(f"- {s}")
        sources_checked = "\n".join(source_lines) if source_lines else "- 无可用数据来源"

        return (
            f"我无法可靠回答这个问题。\n\n"
            f"原因：\n- {reason}\n\n"
            f"已检查的数据来源：\n{sources_checked}\n\n"
            f"需要补充：\n- 请提供更多相关资料或确认数据访问权限。"
        )


source_engine = SourceAttributionEngine()
