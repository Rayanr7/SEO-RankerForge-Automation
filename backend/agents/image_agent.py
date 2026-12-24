from __future__ import annotations

from agents.base import BaseAgent
from tools.image_tool import ImageTool


class ImageAgent(BaseAgent):
    name = "Image Agent"
    task = "Create or select a relevant article cover image."

    def __init__(self, image_tool: ImageTool | None = None):
        self.image_tool = image_tool or ImageTool()

    def execute(self, state: dict) -> dict:
        draft = state.get("draft") or {}
        plan = state.get("content_plan") or {}
        supporting_keywords = plan.get("supporting_keywords") or []
        article_summary = " ".join(
            part
            for part in [
                draft.get("title") or "",
                state.get("primary_keyword") or state["topic"],
                ", ".join(supporting_keywords[:4]),
                state.get("page_title") or "",
            ]
            if part
        )
        cover = self.image_tool.create_cover(
            draft.get("title") or state["topic"],
            state.get("primary_keyword") or state["topic"],
            state.get("website_context", ""),
            state.get("source_image_url"),
            article_summary=article_summary,
            supporting_keywords=supporting_keywords,
            site_id=f"rankforge-user-{state['user_id']}",
        )
        return {**state, "cover": cover}

    def summarize(self, state: dict) -> str:
        cover = state.get("cover") or {}
        return f"Prepared cover image with label '{cover.get('cover_label', 'RankForge Blog')}'."
