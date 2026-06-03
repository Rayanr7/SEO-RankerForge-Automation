from __future__ import annotations

from agents.base import BaseAgent
from services.gemini_service import GeminiService


class WriterAgent(BaseAgent):
    name = "Writer Agent"
    task = "Draft the SEO article body."

    def __init__(self, gemini: GeminiService | None = None):
        self.gemini = gemini or GeminiService()

    def execute(self, state: dict) -> dict:
        draft = self.gemini.generate_article(
            state.get("primary_keyword") or state["topic"],
            state.get("tone", "Professional"),
            state.get("length", "Medium"),
            website_context=state.get("website_context", ""),
            content_plan=state.get("content_plan"),
            research_context=state.get("research_context", ""),
        )
        return {**state, "draft": draft}

    def summarize(self, state: dict) -> str:
        draft = state.get("draft") or {}
        return f"Drafted article '{draft.get('title', 'Untitled')}' using {draft.get('generation_source', 'ai')}."
