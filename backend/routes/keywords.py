from fastapi import APIRouter, Depends

from database import get_db, row_to_dict, utc_now, write_log
from schemas import KeywordRequest
from services.gemini_service import GeminiService
from services.scraper_service import ScraperService
from utils.security import current_user

router = APIRouter()
gemini = GeminiService()
scraper = ScraperService()


@router.post("")
def extract_keywords(payload: KeywordRequest, user: dict = Depends(current_user)):
    page = scraper.scrape_content(payload.url)
    page_context = f"{page['title']}\n{page.get('description', '')}\n{page['text']}"
    suggestions = gemini.generate_keywords(page_context, source_url=payload.url, count=payload.count)
    now = utc_now()
    with get_db() as db:
        for item in suggestions:
            db.execute(
                """
                INSERT INTO keywords
                (user_id, url, keyword, intent, trend_score, market_signal, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user["id"],
                    payload.url,
                    item["keyword"],
                    item["intent"],
                    item.get("trend_score"),
                    item.get("market_signal"),
                    now,
                ),
            )
        rows = db.execute(
            "SELECT * FROM keywords WHERE user_id = ? AND url = ? ORDER BY id DESC LIMIT ?",
            (user["id"], payload.url, len(suggestions)),
        ).fetchall()
    write_log(user["id"], "Trend-aware keyword extraction", "success", f"{payload.url} · {payload.count} keywords")
    return {"source": page["title"], "keywords": [row_to_dict(row) for row in rows]}


@router.get("")
def list_keywords(user: dict = Depends(current_user)):
    with get_db() as db:
        rows = db.execute("SELECT * FROM keywords WHERE user_id = ? ORDER BY created_at DESC", (user["id"],)).fetchall()
    return [row_to_dict(row) for row in rows]
