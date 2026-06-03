from fastapi import APIRouter, Depends, HTTPException

from database import get_db, row_to_dict
from services.gemini_service import GeminiService
from services.scraper_service import ScraperService
from utils.security import current_user

router = APIRouter()
scraper = ScraperService()
gemini = GeminiService()


def _blog(row):
    blog = row_to_dict(row)
    if blog:
        blog["content"] = gemini.clean_article_content(blog.get("content") or "")
        if not (blog.get("image_url") or "").startswith("data:image/"):
            blog["image_url"] = scraper.embedded_cover(blog.get("image_url"), blog.get("keyword") or blog.get("title") or "Blog")
    return blog


@router.get("")
def published_blogs(user: dict = Depends(current_user)):
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM articles WHERE user_id = ? AND status = 'Published' ORDER BY published_at DESC",
            (user["id"],),
        ).fetchall()
    return [_blog(row) for row in rows]


@router.get("/{article_id}")
def published_blog(article_id: int, user: dict = Depends(current_user)):
    with get_db() as db:
        row = db.execute(
            "SELECT * FROM articles WHERE id = ? AND user_id = ? AND status = 'Published'",
            (article_id, user["id"]),
        ).fetchone()
    blog = _blog(row)
    if not blog:
        raise HTTPException(status_code=404, detail="Published blog not found")
    return blog
