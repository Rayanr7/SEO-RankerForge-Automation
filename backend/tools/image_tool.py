from __future__ import annotations

import base64
import re
from pathlib import Path
from urllib.request import Request, urlopen

from services.gemini_service import GeminiService
from services.scraper_service import ScraperService


class ImageTool:
    def __init__(self, gemini: GeminiService | None = None, scraper: ScraperService | None = None):
        self.gemini = gemini or GeminiService()
        self.scraper = scraper or ScraperService()
        self.clipdrop_api_key = self._secret("CLIPDROP_API_KEY")

    def create_cover(
        self,
        title: str,
        keyword: str,
        website_context: str = "",
        image_url: str | None = None,
        *,
        article_summary: str = "",
        supporting_keywords: list[str] | None = None,
    ) -> dict:
        cover_label = self.gemini.generate_cover_label(
            title,
            keyword,
            website_context,
            article_summary=article_summary,
            supporting_keywords=supporting_keywords,
        )
        descriptor = article_summary or website_context or title
        generated_image = self._generate_image(title, keyword, cover_label, descriptor, supporting_keywords or [])
        return {
            "image_url": generated_image or self.scraper.generated_cover(cover_label, descriptor),
            "image_alt": f"Cover image for {title or keyword}",
            "cover_label": cover_label,
        }

    def _generate_image(self, title: str, keyword: str, cover_label: str, descriptor: str, supporting_keywords: list[str]) -> str:
        if not self.clipdrop_api_key:
            return ""

        prompt = self._image_prompt(title, keyword, cover_label, descriptor, supporting_keywords)
        boundary = "rankforge-image-boundary"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="prompt"\r\n\r\n'
            f"{prompt}\r\n"
            f"--{boundary}--\r\n"
        ).encode("utf-8")
        request = Request(
            "https://clipdrop-api.co/text-to-image/v1",
            data=body,
            headers={
                "x-api-key": self.clipdrop_api_key,
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": "RankForge/0.1",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=45) as response:
                mime_type = response.headers.get("content-type", "image/png").split(";", 1)[0]
                image_bytes = response.read(8 * 1024 * 1024 + 1)
            if mime_type.startswith("image/") and len(image_bytes) <= 8 * 1024 * 1024:
                encoded = base64.b64encode(image_bytes).decode("ascii")
                return f"data:{mime_type};base64,{encoded}"
        except Exception:
            return ""
        return ""

    def _image_prompt(self, title: str, keyword: str, cover_label: str, descriptor: str, supporting_keywords: list[str]) -> str:
        topics = ", ".join(item for item in [keyword, *supporting_keywords[:4]] if item)
        clean_descriptor = re.sub(r"https?://\S+", "", descriptor or "")
        clean_descriptor = re.sub(r"\s+", " ", clean_descriptor).strip()
        return (
            "Create a high quality editorial blog cover image that is directly relevant to this article. "
            "No logos, no random website screenshots, no unrelated products, no text in the image. "
            f"Article title: {title}. Primary topic: {keyword}. Cover concept: {cover_label}. "
            f"Supporting topics: {topics}. Context: {clean_descriptor[:900]}. "
            "Use a realistic professional style with clear subject matter, balanced composition, and natural lighting."
        )

    def _secret(self, name: str) -> str | None:
        env_path = Path(__file__).resolve().parents[1] / ".env"
        if not env_path.exists():
            return None
        try:
            for line in env_path.read_text(encoding="utf-8").splitlines():
                clean = line.strip()
                if not clean or clean.startswith("#") or "=" not in clean:
                    continue
                key, raw_value = clean.split("=", 1)
                if key.strip() == name:
                    value = raw_value.strip().strip('"').strip("'")
                    return value or None
        except Exception:
            return None
        return None
