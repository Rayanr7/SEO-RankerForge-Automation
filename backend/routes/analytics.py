from fastapi import APIRouter, Depends

from database import get_db, row_to_dict
from utils.security import current_user

router = APIRouter()


@router.get("/analytics")
def analytics(user: dict = Depends(current_user)):
    with get_db() as db:
        article_counts = {
            row["status"]: row["count"]
            for row in db.execute(
                "SELECT status, COUNT(*) AS count FROM articles WHERE user_id = ? GROUP BY status",
                (user["id"],),
            ).fetchall()
        }
        keyword_count = db.execute("SELECT COUNT(*) AS count FROM keywords WHERE user_id = ?", (user["id"],)).fetchone()["count"]
        recent_logs = db.execute(
            "SELECT * FROM logs WHERE user_id = ? ORDER BY timestamp DESC LIMIT 8",
            (user["id"],),
        ).fetchall()
        recent_agent_logs = db.execute(
            "SELECT * FROM agent_logs WHERE user_id = ? ORDER BY created_at DESC LIMIT 16",
            (user["id"],),
        ).fetchall()
    total = sum(article_counts.values())
    return {
        "total_blogs": total,
        "published": article_counts.get("Published", 0),
        "drafts": article_counts.get("Draft", 0),
        "scheduled": article_counts.get("Scheduled", 0),
        "failed": article_counts.get("Failed", 0),
        "keywords": keyword_count,
        "recent_logs": [row_to_dict(row) for row in recent_logs],
        "recent_agent_logs": [row_to_dict(row) for row in recent_agent_logs],
    }


@router.get("/logs")
def logs(user: dict = Depends(current_user)):
    with get_db() as db:
        rows = db.execute("SELECT * FROM logs WHERE user_id = ? ORDER BY timestamp DESC", (user["id"],)).fetchall()
    return [row_to_dict(row) for row in rows]


@router.get("/logs/agents")
def agent_logs(user: dict = Depends(current_user)):
    with get_db() as db:
        rows = db.execute("SELECT * FROM agent_logs WHERE user_id = ? ORDER BY created_at DESC", (user["id"],)).fetchall()
    return [row_to_dict(row) for row in rows]
