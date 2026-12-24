import html
import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from database import get_db, utc_now, write_log
from agents.orchestrator import OrchestratorAgent
from schemas import ArticleCreate, ArticleGenerateRequest, ArticleImageRegenerateRequest, ArticlePublishRequest, ArticleUpdate, WebsiteTargetRequest
from services.article_service import ArticleService
from services.gemini_service import GeminiService
from services.scraper_service import ScraperService
from tools.image_tool import ImageTool
from tools.wordpress_tool import WordPressTool
from utils.security import current_user

router = APIRouter()
gemini = GeminiService()
scraper = ScraperService()
article_service = ArticleService(gemini, scraper)
orchestrator = OrchestratorAgent()
image_tool = ImageTool(gemini, scraper)
publisher_tool = WordPressTool()


def _article(row):
    return article_service.article_from_row(row)


def _status_from_schedule(status: str, scheduled_at: str | None) -> str:
    return article_service.status_from_schedule(status, scheduled_at)


def _validate_target_url(target_url: str | None) -> dict | None:
    return article_service.validate_target_url(target_url)


def _target_values(validation: dict | None) -> tuple[str | None, str | None, str | None, str | None, str | None, str | None]:
    return article_service.target_values(validation)


def _credential_summary(row) -> dict | None:
    if not row:
        return None
    return {
        "id": row["id"],
        "publisher": row["publisher"],
        "site_url": row["site_url"],
        "username": row["username"],
        "site_id": row["site_id"],
        "collection_id": row["collection_id"],
        "has_secret": bool(row["secret"]),
        "has_api_key": bool(row["api_key"]),
        "updated_at": row["updated_at"],
    }


def _credential_for_user(user_id: int, publisher: str) -> dict | None:
    with get_db() as db:
        row = db.execute(
            "SELECT * FROM publisher_credentials WHERE user_id = ? AND publisher = ?",
            (user_id, publisher),
        ).fetchone()
    return _credential_summary(row)


def _credential_options(user_id: int) -> list[dict]:
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM publisher_credentials WHERE user_id = ? ORDER BY publisher",
            (user_id,),
        ).fetchall()
    return [_credential_summary(row) for row in rows]


def _download_name(title: str, extension: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:64] or "article"
    return f"{slug}.{extension}"


def _markdown_to_html(content: str) -> str:
    output: list[str] = []
    list_type: str | None = None

    def close_list() -> None:
        nonlocal list_type
        if list_type:
            output.append(f"</{list_type}>")
            list_type = None

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            close_list()
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            close_list()
            level = min(6, len(heading.group(1)) + 1)
            output.append(f"<h{level}>{html.escape(heading.group(2))}</h{level}>")
            continue
        bullet = re.match(r"^[-*]\s+(.+)$", line)
        numbered = re.match(r"^\d+[.)]\s+(.+)$", line)
        if bullet or numbered:
            next_type = "ul" if bullet else "ol"
            if list_type != next_type:
                close_list()
                list_type = next_type
                output.append(f"<{list_type}>")
            output.append(f"<li>{html.escape((bullet or numbered).group(1))}</li>")
            continue
        close_list()
        output.append(f"<p>{html.escape(line)}</p>")
    close_list()
    return "\n".join(output)


@router.post("/validate-target")
def validate_target(payload: WebsiteTargetRequest, user: dict = Depends(current_user)):
    return scraper.validate_publish_target(payload.url)


@router.post("/generate")
def generate_article(payload: ArticleGenerateRequest, user: dict = Depends(current_user)):
    article = orchestrator.generate_article(
        user_id=user["id"],
        topic=payload.keyword,
        tone=payload.tone,
        length=payload.length,
        target_url=payload.target_url,
        publisher=payload.publisher,
    )
    write_log(user["id"], "Article generated", "success", article["title"])
    return article


@router.post("")
def create_article(payload: ArticleCreate, user: dict = Depends(current_user)):
    target_url, target_status, suggested_post_url, target_message, image_url, page_title = _target_values(_validate_target_url(payload.target_url))
    cover_label = gemini.generate_cover_label(payload.title, payload.keyword, page_title or target_url or "")
    image_url = scraper.embedded_cover(image_url, cover_label)
    image_alt = f"{payload.keyword} blog cover image"
    status = _status_from_schedule(payload.status, payload.scheduled_at)
    article = article_service.insert_article(
        user_id=user["id"],
        keyword=payload.keyword,
        tone=payload.tone,
        length=payload.length,
        title=payload.title,
        content=payload.content,
        generation_source="manual",
        status=status,
        target_url=target_url,
        target_url_status=target_status,
        suggested_post_url=suggested_post_url,
        target_url_message=target_message,
        image_url=image_url,
        image_alt=image_alt,
        publisher=payload.publisher,
        scheduled_at=payload.scheduled_at,
    )
    write_log(user["id"], "Article saved", "success", article["title"])
    return article


@router.get("")
def list_articles(user: dict = Depends(current_user)):
    with get_db() as db:
        rows = db.execute("SELECT * FROM articles WHERE user_id = ? ORDER BY created_at DESC", (user["id"],)).fetchall()
    return [_article(row) for row in rows]


@router.get("/{article_id}")
def get_article(article_id: int, user: dict = Depends(current_user)):
    with get_db() as db:
        article = _article(db.execute("SELECT * FROM articles WHERE id = ? AND user_id = ?", (article_id, user["id"])).fetchone())
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article


@router.get("/{article_id}/publishing")
def article_publishing_handoff(article_id: int, user: dict = Depends(current_user)):
    article = get_article(article_id, user)
    selected = article.get("publisher") or "wordpress"
    credential = _credential_for_user(user["id"], selected)
    return {
        "article_id": article["id"],
        "selected_publisher": selected,
        "credentials": _credential_options(user["id"]),
        "selected_credential": credential,
        "payload": publisher_tool.prepare_publish_payload(article, credential),
    }


@router.post("/{article_id}/publish")
def publish_article(article_id: int, payload: ArticlePublishRequest, user: dict = Depends(current_user)):
    existing = get_article(article_id, user)
    credential = _credential_for_user(user["id"], payload.publisher)
    if not credential:
        raise HTTPException(status_code=400, detail=f"Save {payload.publisher.title()} credentials before publishing.")

    title = payload.title or existing["title"]
    content = payload.content or existing["content"]
    published_at = utc_now()
    published_url = existing.get("suggested_post_url") or existing.get("target_url") or credential.get("site_url")
    article = article_service.update_article(
        article_id,
        user["id"],
        title=title,
        content=content,
        generation_source=payload.generation_source or existing.get("generation_source"),
        status="Published",
        scheduled_at=None,
        published_at=published_at,
        publisher=payload.publisher,
        published_url=published_url,
    )
    write_log(user["id"], f"Published via {payload.publisher.title()}", "success", article["title"])
    return {
        "article": article,
        "handoff": publisher_tool.prepare_publish_payload(article, credential),
        "message": "Published and added to Blogs.",
    }


@router.get("/{article_id}/preview")
def article_publish_preview(article_id: int, user: dict = Depends(current_user)):
    article = get_article(article_id, user)
    return scraper.build_publish_preview(article)


@router.get("/{article_id}/download/markdown")
def download_markdown(article_id: int, user: dict = Depends(current_user)):
    article = get_article(article_id, user)
    _, _, image_extension = scraper.downloadable_image(article)
    filename = _download_name(article["title"], "md")
    image_name = _download_name(article["title"], image_extension)
    markdown = f"# {article['title']}\n\n![{article.get('image_alt') or article['title']}]({image_name})\n\n{article['content']}\n"
    return Response(
        markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{article_id}/download/html")
def download_html(article_id: int, user: dict = Depends(current_user)):
    article = get_article(article_id, user)
    preview = scraper.build_publish_preview(article)
    theme = preview["theme"]
    font_family = re.sub(r"[^A-Za-z0-9 ,\"'-]", "", theme.get("font_family") or "Inter, Arial, sans-serif")
    alignment = "center" if theme.get("alignment") == "center" else "left"
    document = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(article["title"])}</title>
  <style>
    body {{ margin: 0; background: {theme["background"]}; color: {theme["text"]}; font-family: {font_family}; }}
    main {{ width: min(820px, calc(100% - 40px)); margin: 0 auto; padding: 48px 0; }}
    h1 {{ margin: 0 0 22px; font-size: clamp(38px, 7vw, 68px); line-height: 1.04; text-align: {alignment}; }}
    h2, h3 {{ margin-top: 32px; color: {theme["text"]}; }}
    p, li {{ color: {theme["text"]}; font-size: 18px; line-height: 1.75; }}
    img {{ display: block; width: 100%; aspect-ratio: 1200 / 630; object-fit: cover; margin: 0 0 34px; border-radius: 14px; }}
  </style>
</head>
<body>
  <main>
    <h1>{html.escape(article["title"])}</h1>
    <img src="{scraper.image_data_url(article)}" alt="{html.escape(article.get("image_alt") or article["title"])}">
    {_markdown_to_html(article["content"])}
  </main>
</body>
</html>"""
    return Response(
        document,
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{_download_name(article["title"], "html")}"'},
    )


@router.get("/{article_id}/download/image")
def download_image(article_id: int, user: dict = Depends(current_user)):
    article = get_article(article_id, user)
    image_bytes, mime_type, extension = scraper.downloadable_image(article)
    return Response(
        image_bytes,
        media_type=mime_type,
        headers={"Content-Disposition": f'attachment; filename="{_download_name(article["title"], extension)}"'},
    )


@router.put("/{article_id}")
def update_article(article_id: int, payload: ArticleUpdate, user: dict = Depends(current_user)):
    existing = get_article(article_id, user)
    next_title = payload.title if payload.title is not None else existing["title"]
    next_content = payload.content if payload.content is not None else existing["content"]
    next_generation_source = payload.generation_source if payload.generation_source is not None else existing["generation_source"]
    next_publisher = payload.publisher if payload.publisher is not None else existing.get("publisher")
    schedule_supplied = "scheduled_at" in payload.model_fields_set
    next_scheduled_at = payload.scheduled_at if schedule_supplied else existing["scheduled_at"]
    requested_status = payload.status or existing["status"]
    if requested_status == "Scheduled" and not next_scheduled_at:
        requested_status = "Draft"
    next_status = _status_from_schedule(requested_status, next_scheduled_at)
    published_at = existing["published_at"]
    if next_status == "Published" and not published_at:
        published_at = utc_now()
    article = article_service.update_article(
        article_id,
        user["id"],
        title=next_title,
        content=next_content,
        generation_source=next_generation_source,
        status=next_status,
        scheduled_at=next_scheduled_at,
        published_at=published_at,
        publisher=next_publisher,
    )
    write_log(user["id"], f"Article {next_status.lower()}", "success", article["title"])
    return article


def _regenerate_article_blog(article_id: int, user: dict) -> dict:
    existing = get_article(article_id, user)
    draft = gemini.generate_article(
        existing["keyword"],
        existing["tone"],
        existing["length"],
        website_context=existing.get("target_url") or "",
    )
    article = article_service.update_generated_content(
        article_id,
        user["id"],
        title=draft["title"],
        content=draft["content"],
        generation_source=draft["generation_source"],
    )
    write_log(user["id"], "Article content regenerated", "success", article["title"])
    return article


@router.post("/{article_id}/regenerate/blog")
def regenerate_article_blog(article_id: int, user: dict = Depends(current_user)):
    return _regenerate_article_blog(article_id, user)


@router.post("/{article_id}/regenerate/image")
def regenerate_article_image(
    article_id: int,
    payload: ArticleImageRegenerateRequest,
    user: dict = Depends(current_user),
):
    existing = get_article(article_id, user)
    cover = image_tool.create_cover(
        payload.title,
        existing["keyword"],
        existing.get("target_url") or "",
        article_summary=payload.content[:2000],
        supporting_keywords=[],
        site_id=f"rankforge-user-{user['id']}",
    )
    article = article_service.update_article_cover(
        article_id,
        user["id"],
        image_url=cover["image_url"],
        image_alt=cover["image_alt"],
        image_metadata=cover.get("image_metadata"),
    )
    write_log(user["id"], "Article cover image regenerated", "success", article["title"])
    return article


@router.post("/{article_id}/regenerate")
def regenerate_article(article_id: int, user: dict = Depends(current_user)):
    return _regenerate_article_blog(article_id, user)


@router.delete("/{article_id}")
def delete_article(article_id: int, user: dict = Depends(current_user)):
    existing = get_article(article_id, user)
    with get_db() as db:
        db.execute("DELETE FROM articles WHERE id = ? AND user_id = ?", (article_id, user["id"]))
    write_log(user["id"], "Article deleted", "success", existing["title"])
    return {"message": "Article deleted"}
