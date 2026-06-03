from __future__ import annotations

from agents.base import BaseAgent
from tools.keyword_tool import KeywordTool


class KeywordResearchAgent(BaseAgent):
    name = "Keyword Agent"
    task = "Find primary and supporting SEO keywords for the user topic."

    def __init__(self, keyword_tool: KeywordTool | None = None):
        self.keyword_tool = keyword_tool or KeywordTool()

    def execute(self, state: dict) -> dict:
        topic = state["topic"]
        suggestions = self.keyword_tool.suggest_from_topic(topic, count=8)
        primary = topic.strip()
        return {
            **state,
            "primary_keyword": primary,
            "keyword_ideas": suggestions,
        }

    def summarize(self, state: dict) -> str:
        ideas = state.get("keyword_ideas") or []
        return f"Selected '{state.get('primary_keyword')}' and generated {len(ideas)} supporting keyword ideas."
