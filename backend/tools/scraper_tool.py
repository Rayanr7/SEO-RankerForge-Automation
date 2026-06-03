from __future__ import annotations

from services.scraper_service import ScraperService


class ScraperTool:
    def __init__(self, scraper: ScraperService | None = None):
        self.scraper = scraper or ScraperService()

    def scrape(self, url: str) -> dict:
        return self.scraper.scrape_content(url)

    def validate_target(self, url: str) -> dict:
        return self.scraper.validate_publish_target(url)

    def preview(self, article: dict) -> dict:
        return self.scraper.build_publish_preview(article)
