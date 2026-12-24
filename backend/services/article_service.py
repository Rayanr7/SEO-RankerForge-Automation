from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import HTTPException

from database import get_db, row_to_dict, utc_now
from services.gemini_service import GeminiService
from services.scraper_service import ScraperService


class ArticleService:
    def __init__(self, gemini: GeminiService | None = None, scraper: ScraperService | None = None):
        self.gemini = gemini or GeminiService()
        self.scraper = scraper or ScraperService()

    def article_from_row(self, row):
        article = row_to_dict(row)
        if article:
            article["content"] = self.gemini.clean_article_content(article.get("content") or "")
            image_metadata = article.get("image_metadata")
            if isinstance(image_metadata, str):
                try:
                    image_metadata = json.loads(image_metadata)
                except json.JSONDecodeError:
                    image_metadata = None
            article["image_metadata"] = image_metadata if isinstance(image_metadata, dict) else None
            if not (article.get("image_url") or "").startswith("data:image/"):
                article["image_url"] = self.scraper.embedded_cover(
                    article.get("image_url"),
                    article.get("keyword") or article.get("title") or "Blog",
                )
        return article

    def get_article(self, article_id: int, user_id: int) -> dict | None:
        with get_db() as db:
            row = db.execute("SELECT * FROM articles WHERE id = ? AND user_id = ?", (article_id, user_id)).fetchone()
        return self.article_from_row(row)

    def status_from_schedule(self, status: str, scheduled_at: str | None) -> str:
        if status == "Published":
            return "Published"
        if scheduled_at:
            try:
                scheduled = datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
                if scheduled.tzinfo is None:
                    scheduled = scheduled.replace(tzinfo=timezone.utc)
                if scheduled > datetime.now(timezone.utc):
                    return "Scheduled"
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="scheduled_at must be an ISO datetime") from exc
        return status or "Draft"

    def validate_target_url(self, target_url: str | None) -> dict | None:
        if not target_url or not target_url.strip():
            return None
        result = self.scraper.validate_publish_target(target_url)
        if result["status"] == "incorrect":
            raise HTTPException(status_code=400, detail=result["message"])
        return result

    def target_values(self, validation: dict | None) -> tuple[str | None, str | None, str | None, str | None, str | None, str | None]:
        if not validation:
            return None, None, None, None, None, None
        return (
            validation.get("final_url") or validation.get("normalized_url"),
            validation.get("status"),
            validation.get("suggested_url"),
            validation.get("message"),
            validation.get("image_url"),
            validation.get("page_title"),
        )

    def insert_article(
        self,
        *,
        user_id: int,
        keyword: str,
        tone: str,
        length: str,
        title: str,
        content: str,
        generation_source: str,
        status: str = "Draft",
        target_url: str | None = None,
        target_url_status: str | None = None,
        suggested_post_url: str | None = None,
        target_url_message: str | None = None,
        image_url: str | None = None,
        image_alt: str | None = None,
        image_metadata: dict | None = None,
        publisher: str = "wordpress",
        published_url: str | None = None,
        scheduled_at: str | None = None,
    ) -> dict:
        now = utc_now()
        with get_db() as db:
            cursor = db.execute(
                """
                INSERT INTO articles
                (user_id, keyword, tone, length, title, content, generation_source, status, target_url, target_url_status, suggested_post_url, target_url_message, image_url, image_alt, image_metadata, publisher, published_url, scheduled_at, created_at, updated_at, published_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    keyword,
                    tone,
                    length,
                    title,
                    content,
                    generation_source,
                    status,
                    target_url,
                    target_url_status,
                    suggested_post_url,
                    target_url_message,
                    image_url,
                    image_alt,
                    json.dumps(image_metadata, ensure_ascii=False) if image_metadata else None,
                    publisher,
                    published_url,
                    scheduled_at,
                    now,
                    now,
                    now if status == "Published" else None,
                ),
            )
            return self.article_from_row(db.execute("SELECT * FROM articles WHERE id = ?", (cursor.lastrowid,)).fetchone())

    def update_article(
        self,
        article_id: int,
        user_id: int,
        *,
        title: str,
        content: str,
        generation_source: str | None,
        status: str,
        scheduled_at: str | None,
        published_at: str | None,
        publisher: str | None = None,
        published_url: str | None = None,
    ) -> dict:
        with get_db() as db:
            db.execute(
                """
                UPDATE articles
                SET title = ?, content = ?, generation_source = ?, status = ?, scheduled_at = ?, updated_at = ?, published_at = ?,
                    publisher = COALESCE(?, publisher), published_url = COALESCE(?, published_url)
                WHERE id = ? AND user_id = ?
                """,
                (title, content, generation_source, status, scheduled_at, utc_now(), published_at, publisher, published_url, article_id, user_id),
            )
            return self.article_from_row(db.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone())

    def update_generated_content(
        self,
        article_id: int,
        user_id: int,
        *,
        title: str,
        content: str,
        generation_source: str,
    ) -> dict:
        with get_db() as db:
            db.execute(
                """
                UPDATE articles
                SET title = ?, content = ?, generation_source = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (title, content, generation_source, utc_now(), article_id, user_id),
            )
            row = db.execute(
                "SELECT * FROM articles WHERE id = ? AND user_id = ?",
                (article_id, user_id),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Article not found")
        return self.article_from_row(row)

    def update_article_cover(
        self,
        article_id: int,
        user_id: int,
        *,
        image_url: str,
        image_alt: str,
        image_metadata: dict | None,
    ) -> dict:
        with get_db() as db:
            db.execute(
                """
                UPDATE articles
                SET image_url = ?, image_alt = ?, image_metadata = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    image_url,
                    image_alt,
                    json.dumps(image_metadata, ensure_ascii=False) if image_metadata else None,
                    utc_now(),
                    article_id,
                    user_id,
                ),
            )
            row = db.execute(
                "SELECT * FROM articles WHERE id = ? AND user_id = ?",
                (article_id, user_id),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Article not found")
        return self.article_from_row(row)
