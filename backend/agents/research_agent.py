from __future__ import annotations

from agents.base import BaseAgent
from services.article_service import ArticleService
from tools.scraper_tool import ScraperTool


class ResearchAgent(BaseAgent):
    name = "Research Agent"
    task = "Validate the target website and collect source context."

    def __init__(self, scraper_tool: ScraperTool | None = None, article_service: ArticleService | None = None):
        self.scraper_tool = scraper_tool or ScraperTool()
        self.article_service = article_service or ArticleService()

    def execute(self, state: dict) -> dict:
        target_url = state.get("target_url")
        validation = self.article_service.validate_target_url(target_url)
        target_url, target_status, suggested_post_url, target_message, image_url, page_title = self.article_service.target_values(validation)
        website_context = " ".join(part for part in [page_title or "", target_message or "", target_url or ""] if part)
        research_context = "\n".join(
            part
            for part in [
                f"Target page title: {page_title}" if page_title else "",
                f"Target URL: {target_url}" if target_url else "",
                f"Publishing fit: {target_message}" if target_message else "",
            ]
            if part
        )
        return {
            **state,
            "target_validation": validation,
            "target_url": target_url,
            "target_url_status": target_status,
            "suggested_post_url": suggested_post_url,
            "target_url_message": target_message,
            "source_image_url": image_url,
            "page_title": page_title,
            "website_context": website_context,
            "research_context": research_context,
        }

    def summarize(self, state: dict) -> str:
        status = state.get("target_url_status") or "no target URL"
        return f"Research context prepared with target status: {status}."
