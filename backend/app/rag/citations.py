class CitationFormatter:
    def format_citation(self, chunk: dict) -> str:
        citation_id = chunk.get("citation_id", "")
        file_name = chunk.get("file_name", "未知文件")
        page = chunk.get("page")
        score = chunk.get("score", 0)

        if page:
            return f"[{citation_id}] {file_name}，第 {page} 页 (相关度: {score:.0%})"
        return f"[{citation_id}] {file_name} (相关度: {score:.0%})"

    def format_citations_list(self, chunks: list[dict]) -> str:
        if not chunks:
            return "无引用来源"
        lines = [self.format_citation(c) for c in chunks]
        return "\n".join(lines)


citation_formatter = CitationFormatter()
