from __future__ import annotations

from agents.base import BaseAgent
from services.gemini_service import GeminiService


class SEOOptimizationAgent(BaseAgent):
    name = "SEO Optimizer Agent"
    task = "Analyze the draft and prepare SEO recommendations for publishing."

    def __init__(self, gemini: GeminiService | None = None):
        self.gemini = gemini or GeminiService()

    def execute(self, state: dict) -> dict:
        draft = state.get("draft") or {}
        keyword = state.get("primary_keyword") or state["topic"]
        seo_report = self.gemini.analyze_seo(f"{draft.get('title', '')}\n{draft.get('content', '')}")
        recommendations = []
        title = draft.get("title", "")
        content = draft.get("content", "")
        if keyword.lower() not in title.lower():
            recommendations.append("Use the primary keyword in the title.")
        if keyword.lower() not in content[:300].lower():
            recommendations.append("Mention the primary keyword in the opening section.")
        if seo_report.get("headings", 0) < 3:
            recommendations.append("Add more descriptive Markdown headings.")
        if seo_report.get("word_count", 0) < 300:
            recommendations.append("Add more depth before publishing.")
        if not recommendations:
            recommendations.append("Draft is ready for cover-image and publishing handoff.")
        return {**state, "seo_report": {**seo_report, "recommendations": recommendations}}

    def summarize(self, state: dict) -> str:
        report = state.get("seo_report") or {}
        return f"SEO scorecard: {report.get('word_count', 0)} words, {report.get('headings', 0)} headings, {len(report.get('recommendations') or [])} recommendations."
