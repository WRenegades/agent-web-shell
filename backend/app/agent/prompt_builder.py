class PromptBuilder:
    def build_chat_prompt(
        self,
        user_message: str,
        memories: list[dict] = None,
        rag_chunks: list[dict] = None,
        file_summaries: list[dict] = None,
    ) -> list[dict]:
        messages = []

        system_parts = ["你是一个有用的 AI 助手。回答时请使用中文。"]

        if memories:
            memory_text = "\n".join([f"- {m['content']}" for m in memories[:10]])
            system_parts.append(f"\n\n用户长期记忆：\n{memory_text}")

        if rag_chunks:
            chunk_text = "\n\n".join(
                [f"[{c['citation_id']}] {c['text'][:500]}" for c in rag_chunks[:5]]
            )
            system_parts.append(f"\n\n知识库检索结果：\n{chunk_text}")

        if file_summaries:
            file_text = "\n".join(
                [f"- {f['name']} ({f['status']})" for f in file_summaries[:10]]
            )
            system_parts.append(f"\n\n当前上传文件：\n{file_text}")

        system_parts.append(
            "\n\n回答规则：\n"
            "1. 如果资料不足，明确拒答，不要编造\n"
            "2. 引用知识库时使用 [KB-1] 等编号\n"
            "3. 回答末尾标注数据来源\n"
            "4. 涉及文件操作时提醒用户需要确认"
        )

        messages.append({"role": "system", "content": "".join(system_parts)})
        messages.append({"role": "user", "content": user_message})

        return messages


prompt_builder = PromptBuilder()
