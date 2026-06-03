from __future__ import annotations


class WordPressTool:
    def prepare_publish_payload(self, article: dict, credential: dict | None = None) -> dict:
        publisher = article.get("publisher") or (credential or {}).get("publisher") or "wordpress"
        destination = article.get("suggested_post_url") or article.get("target_url") or (credential or {}).get("site_url")
        credential_summary = None
        if credential:
            credential_summary = {
                "publisher": credential.get("publisher"),
                "site_url": credential.get("site_url"),
                "username": credential.get("username"),
                "site_id": credential.get("site_id"),
                "collection_id": credential.get("collection_id"),
                "has_secret": bool(credential.get("secret") or credential.get("has_secret")),
                "has_api_key": bool(credential.get("api_key") or credential.get("has_api_key")),
            }
        return {
            "publisher": publisher,
            "ready": bool(credential),
            "title": article.get("title"),
            "content": article.get("content"),
            "target_url": destination,
            "credential": credential_summary,
            "message": (
                f"Article prepared for {publisher.title()} publishing handoff."
                if credential
                else f"Save {publisher.title()} credentials before publishing."
            ),
        }
