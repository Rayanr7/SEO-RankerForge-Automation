from __future__ import annotations

from services.gemini_service import GeminiService


class KeywordTool:
    def __init__(self, gemini: GeminiService | None = None):
        self.gemini = gemini or GeminiService()

    def suggest_from_topic(self, topic: str, count: int = 8) -> list[dict]:
        context = f"Topic: {topic}\nGenerate SEO keyword ideas for a blog article."
        return self.gemini.generate_keywords(context, count=count)

    def suggest_from_page(self, page_context: str, source_url: str, count: int = 20) -> list[dict]:
        return self.gemini.generate_keywords(page_context, source_url=source_url, count=count)
