class CitationManager:
    def __init__(self, auto_insert=True):
        self.auto_insert = auto_insert
        self.citations = []
        self.counter = 0

    def toggle(self):
        self.auto_insert = not self.auto_insert
        return self.auto_insert

    def add_citation(self, source_name: str, page: int = None) -> str:
        self.counter += 1
        token = f"[참고{self.counter:03d}]"
        entry = {
            "id": self.counter,
            "token": token if self.auto_insert else "",
            "source": source_name,
            "page": page,
        }
        self.citations.append(entry)
        return token if self.auto_insert else ""

    def render_bibliography(self) -> str:
        lines = ["--- 출처 목록 ---"]
        for c in self.citations:
            if self.auto_insert:
                num = f"[참고{c['id']:03d}]"
                page_part = f" (p.{c['page']})" if c.get("page") else ""
                lines.append(f"{num} {c['source']}{page_part}")
            else:
                # 번호 없이 표시
                page_part = f" (p.{c['page']})" if c.get("page") else ""
                lines.append(f"- {c['source']}{page_part}")
        return "\n".join(lines)

    def render_text_with_citations(self, text: str) -> str:
        # Placeholder for insertion logic
        return text
