from __future__ import annotations

from database import get_db, row_to_dict
from agents.base import BaseAgent
from services.article_service import ArticleService
from tools.wordpress_tool import WordPressTool


class PublishingAgent(BaseAgent):
    name = "Publishing Agent"
    task = "Persist the generated article and prepare publishing handoff."

    def __init__(self, article_service: ArticleService | None = None, wordpress_tool: WordPressTool | None = None):
        self.article_service = article_service or ArticleService()
        self.wordpress_tool = wordpress_tool or WordPressTool()

    def _credential(self, user_id: int, publisher: str) -> dict | None:
        with get_db() as db:
            return row_to_dict(
                db.execute(
                    "SELECT * FROM publisher_credentials WHERE user_id = ? AND publisher = ?",
                    (user_id, publisher),
                ).fetchone()
            )

    def execute(self, state: dict) -> dict:
        draft = state.get("draft") or {}
        cover = state.get("cover") or {}
        publisher = state.get("publisher") or "wordpress"
        article = self.article_service.insert_article(
            user_id=state["user_id"],
            keyword=state.get("primary_keyword") or state["topic"],
            tone=state.get("tone", "Professional"),
            length=state.get("length", "Medium"),
            title=draft["title"],
            content=draft["content"],
            generation_source=draft.get("generation_source", "agent_workflow"),
            status="Draft",
            target_url=state.get("target_url"),
            target_url_status=state.get("target_url_status"),
            suggested_post_url=state.get("suggested_post_url"),
            target_url_message=state.get("target_url_message"),
            image_url=cover.get("image_url"),
            image_alt=cover.get("image_alt"),
            image_metadata=cover.get("image_metadata"),
            publisher=publisher,
        )
        credential = self._credential(state["user_id"], publisher)
        return {
            **state,
            "article": article,
            "article_id": article["id"],
            "publishing_payload": self.wordpress_tool.prepare_publish_payload(article, credential),
        }

    def summarize(self, state: dict) -> str:
        article = state.get("article") or {}
        payload = state.get("publishing_payload") or {}
        readiness = "ready" if payload.get("ready") else "waiting for saved credentials"
        return f"Saved draft article #{article.get('id')} for {payload.get('publisher', 'publisher')} handoff; {readiness}."
