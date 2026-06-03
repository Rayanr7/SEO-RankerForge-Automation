from __future__ import annotations

from agents.base import BaseAgent
from services.scraper_service import ScraperService


class AnalyticsAgent(BaseAgent):
    name = "Analytics Agent"
    task = "Estimate SEO performance and record workflow analytics."

    def __init__(self, scraper: ScraperService | None = None):
        self.scraper = scraper or ScraperService()

    def execute(self, state: dict) -> dict:
        article = state.get("article") or {}
        ranking = self.scraper.estimate_ranking(article)
        article["ranking"] = ranking
        return {**state, "article": article, "ranking": ranking}

    def summarize(self, state: dict) -> str:
        ranking = state.get("ranking") or {}
        return f"Projected SEO lift {ranking.get('lift', 0)} points; estimated rank {ranking.get('before_rank', '?')} to {ranking.get('after_rank', '?')}."
