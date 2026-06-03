from fastapi import APIRouter, Depends, HTTPException

from database import get_db, row_to_dict, utc_now, write_log
from schemas import PublisherCredentialUpsert
from utils.security import current_user

router = APIRouter()

PUBLISHERS = {"wordpress", "ghost", "webflow"}


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def _credential(row):
    credential = row_to_dict(row)
    if not credential:
        return None
    return {
        "id": credential["id"],
        "publisher": credential["publisher"],
        "site_url": credential.get("site_url"),
        "username": credential.get("username"),
        "site_id": credential.get("site_id"),
        "collection_id": credential.get("collection_id"),
        "has_secret": bool(credential.get("secret")),
        "has_api_key": bool(credential.get("api_key")),
        "created_at": credential["created_at"],
        "updated_at": credential["updated_at"],
    }


@router.get("")
def list_credentials(user: dict = Depends(current_user)):
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM publisher_credentials WHERE user_id = ? ORDER BY publisher",
            (user["id"],),
        ).fetchall()
    return [_credential(row) for row in rows]


@router.put("/{publisher}")
def save_credential(publisher: str, payload: PublisherCredentialUpsert, user: dict = Depends(current_user)):
    publisher = publisher.lower()
    if publisher not in PUBLISHERS or payload.publisher != publisher:
        raise HTTPException(status_code=400, detail="Unsupported publisher")

    now = utc_now()
    values = {
        "site_url": _clean(payload.site_url),
        "username": _clean(payload.username),
        "secret": _clean(payload.secret),
        "api_key": _clean(payload.api_key),
        "site_id": _clean(payload.site_id),
        "collection_id": _clean(payload.collection_id),
    }

    with get_db() as db:
        existing = db.execute(
            "SELECT * FROM publisher_credentials WHERE user_id = ? AND publisher = ?",
            (user["id"], publisher),
        ).fetchone()

        if existing:
            values["secret"] = values["secret"] if values["secret"] is not None else existing["secret"]
            values["api_key"] = values["api_key"] if values["api_key"] is not None else existing["api_key"]
            db.execute(
                """
                UPDATE publisher_credentials
                SET site_url = ?, username = ?, secret = ?, api_key = ?, site_id = ?, collection_id = ?, updated_at = ?
                WHERE user_id = ? AND publisher = ?
                """,
                (
                    values["site_url"],
                    values["username"],
                    values["secret"],
                    values["api_key"],
                    values["site_id"],
                    values["collection_id"],
                    now,
                    user["id"],
                    publisher,
                ),
            )
        else:
            db.execute(
                """
                INSERT INTO publisher_credentials
                (user_id, publisher, site_url, username, secret, api_key, site_id, collection_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user["id"],
                    publisher,
                    values["site_url"],
                    values["username"],
                    values["secret"],
                    values["api_key"],
                    values["site_id"],
                    values["collection_id"],
                    now,
                    now,
                ),
            )
        credential = _credential(
            db.execute(
                "SELECT * FROM publisher_credentials WHERE user_id = ? AND publisher = ?",
                (user["id"], publisher),
            ).fetchone()
        )
    write_log(user["id"], "Publisher credentials saved", "success", publisher)
    return credential
