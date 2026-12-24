from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

DB_PATH = Path(__file__).with_name("rankforge.db")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                keyword TEXT NOT NULL,
                tone TEXT NOT NULL,
                length TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                generation_source TEXT,
                status TEXT NOT NULL,
                target_url TEXT,
                target_url_status TEXT,
                suggested_post_url TEXT,
                target_url_message TEXT,
                image_url TEXT,
                image_alt TEXT,
                image_metadata TEXT,
                publisher TEXT DEFAULT 'wordpress',
                published_url TEXT,
                scheduled_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                published_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS keywords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                url TEXT NOT NULL,
                keyword TEXT NOT NULL,
                intent TEXT NOT NULL,
                trend_score INTEGER,
                market_signal TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                status TEXT NOT NULL,
                detail TEXT,
                timestamp TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                article_id INTEGER,
                agent_name TEXT NOT NULL,
                task TEXT NOT NULL,
                execution_time_ms INTEGER NOT NULL,
                output_summary TEXT,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(article_id) REFERENCES articles(id)
            );

            CREATE TABLE IF NOT EXISTS publisher_credentials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                publisher TEXT NOT NULL,
                site_url TEXT,
                username TEXT,
                secret TEXT,
                api_key TEXT,
                site_id TEXT,
                collection_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(user_id, publisher),
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
            """
        )
        _ensure_column(db, "articles", "target_url", "TEXT")
        _ensure_column(db, "articles", "generation_source", "TEXT")
        _ensure_column(db, "articles", "target_url_status", "TEXT")
        _ensure_column(db, "articles", "suggested_post_url", "TEXT")
        _ensure_column(db, "articles", "target_url_message", "TEXT")
        _ensure_column(db, "articles", "image_url", "TEXT")
        _ensure_column(db, "articles", "image_alt", "TEXT")
        _ensure_column(db, "articles", "image_metadata", "TEXT")
        _ensure_column(db, "articles", "publisher", "TEXT DEFAULT 'wordpress'")
        _ensure_column(db, "articles", "published_url", "TEXT")
        _ensure_column(db, "keywords", "trend_score", "INTEGER")
        _ensure_column(db, "keywords", "market_signal", "TEXT")
        _ensure_column(db, "publisher_credentials", "site_url", "TEXT")
        _ensure_column(db, "publisher_credentials", "username", "TEXT")
        _ensure_column(db, "publisher_credentials", "secret", "TEXT")
        _ensure_column(db, "publisher_credentials", "api_key", "TEXT")
        _ensure_column(db, "publisher_credentials", "site_id", "TEXT")
        _ensure_column(db, "publisher_credentials", "collection_id", "TEXT")


def _ensure_column(db: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in columns:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row else None


def write_log(user_id: int | None, action: str, status: str = "success", detail: str | None = None) -> None:
    with get_db() as db:
        db.execute(
            "INSERT INTO logs (user_id, action, status, detail, timestamp) VALUES (?, ?, ?, ?, ?)",
            (user_id, action, status, detail, utc_now()),
        )


def write_agent_log(
    user_id: int | None,
    article_id: int | None,
    agent_name: str,
    task: str,
    execution_time_ms: int,
    output_summary: str | None,
    status: str = "success",
) -> None:
    with get_db() as db:
        db.execute(
            """
            INSERT INTO agent_logs
            (user_id, article_id, agent_name, task, execution_time_ms, output_summary, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, article_id, agent_name, task, execution_time_ms, output_summary, status, utc_now()),
        )


def publish_due_articles() -> None:
    now = utc_now()
    with get_db() as db:
        rows = db.execute(
            "SELECT id, user_id, title FROM articles WHERE status = 'Scheduled' AND scheduled_at <= ?",
            (now,),
        ).fetchall()
        for row in rows:
            db.execute(
                "UPDATE articles SET status = 'Published', published_at = ?, updated_at = ? WHERE id = ?",
                (now, now, row["id"]),
            )
            db.execute(
                "INSERT INTO logs (user_id, action, status, detail, timestamp) VALUES (?, ?, ?, ?, ?)",
                (row["user_id"], "Article auto-published", "success", row["title"], now),
            )
