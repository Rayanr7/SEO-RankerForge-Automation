from __future__ import annotations

from agents.base import BaseAgent


class ContentPlannerAgent(BaseAgent):
    name = "Content Planner Agent"
    task = "Create an article plan from keywords and research context."

    def execute(self, state: dict) -> dict:
        keyword = state.get("primary_keyword") or state["topic"]
        ideas = state.get("keyword_ideas") or []
        supporting = [item.get("keyword") for item in ideas if item.get("keyword")][:5]
        outline = [
            f"Explain the reader problem behind {keyword}.",
            "Compare practical options and decision criteria.",
            "Add examples tied to the target website context.",
            "Close with useful next steps without a generic conclusion.",
        ]
        return {
            **state,
            "content_plan": {
                "primary_keyword": keyword,
                "supporting_keywords": supporting,
                "outline": outline,
                "tone": state.get("tone", "Professional"),
                "length": state.get("length", "Medium"),
            },
        }

    def summarize(self, state: dict) -> str:
        plan = state.get("content_plan") or {}
        return f"Prepared {len(plan.get('outline') or [])} outline points and {len(plan.get('supporting_keywords') or [])} supporting keywords."
