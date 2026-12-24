from __future__ import annotations

import base64
import binascii
import json
import logging
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from services.gemini_service import GeminiService
from services.diffusers_image_service import DiffusersImageService
from services.scraper_service import ScraperService
from tools.blog_image_finder_tool import BlogImageFinder


logger = logging.getLogger(__name__)


class ImageTool:
    def __init__(
        self,
        gemini: GeminiService | None = None,
        scraper: ScraperService | None = None,
        blog_image_finder: BlogImageFinder | None = None,
        diffusers_image_service: DiffusersImageService | None = None,
    ):
        self.gemini = gemini or GeminiService()
        self.scraper = scraper or ScraperService()
        self.blog_image_finder = blog_image_finder or BlogImageFinder()
        self.diffusers_image_service = diffusers_image_service or DiffusersImageService()
        self.openai_api_key = self._secret("OPENAI_API_KEY")
        self.openai_image_model = self._secret("OPENAI_IMAGE_MODEL") or "gpt-image-2.6-flare"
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
        site_id: str = "rankforge",
    ) -> dict:
        cover_label = self.gemini.generate_cover_label(
            title,
            keyword,
            website_context,
            article_summary=article_summary,
            supporting_keywords=supporting_keywords,
        )
        descriptor = article_summary or website_context or title
        stock_image = self.blog_image_finder.find_cover(
            title,
            keyword,
            descriptor,
            supporting_keywords or [],
            site_id,
        )
        generated_image = (
            stock_image["image_url"]
            if stock_image
            else self._generate_image(title, keyword, cover_label, descriptor, supporting_keywords or [])
        )
        cover = {
            "image_url": generated_image or self.scraper.generated_cover(cover_label, descriptor),
            "image_alt": f"Cover image for {title or keyword}",
            "cover_label": cover_label,
        }
        if stock_image:
            cover["image_alt"] = stock_image["image_alt"]
            cover["image_metadata"] = stock_image["image_metadata"]
        return cover

    def _generate_image(self, title: str, keyword: str, cover_label: str, descriptor: str, supporting_keywords: list[str]) -> str:
        prompt = self._image_prompt(title, keyword, cover_label, descriptor, supporting_keywords)
        local_image = self.diffusers_image_service.generate(prompt)
        if local_image:
            return local_image
        if self.openai_api_key:
            image = self._generate_openai_image(prompt)
            if image:
                return image
        if not self.clipdrop_api_key:
            return ""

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
            logger.warning("Clipdrop returned an unsupported or oversized cover image.")
        except HTTPError as exc:
            logger.warning("Clipdrop image generation returned HTTP %s.", exc.code)
        except (URLError, TimeoutError) as exc:
            logger.warning("Could not connect to Clipdrop for cover image generation: %s", exc)
        except OSError as exc:
            logger.warning("Could not read the Clipdrop cover image: %s", exc)
        return ""

    def _generate_openai_image(self, prompt: str) -> str:
        body = {
            "model": self.openai_image_model,
            "prompt": prompt,
            "size": "1536x1024",
            "quality": "medium",
            "output_format": "png",
            "n": 1,
        }
        request = Request(
            "https://api.openai.com/v1/images/generations",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.openai_api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "RankForge/0.1",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=180) as response:
                response_data = json.loads(response.read(24 * 1024 * 1024 + 1).decode("utf-8"))
        except HTTPError as exc:
            try:
                error_data = json.loads(exc.read().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                error_data = {}
            provider_error = error_data.get("error")
            detail = provider_error.get("message") if isinstance(provider_error, dict) else None
            detail = detail.strip()[:240] if isinstance(detail, str) else ""
            logger.warning(
                "OpenAI image generation returned HTTP %s%s.",
                exc.code,
                f": {detail}" if detail else "",
            )
            return ""
        except (URLError, TimeoutError) as exc:
            logger.warning("Could not connect to OpenAI for cover image generation: %s", exc)
            return ""
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            logger.warning("OpenAI returned an invalid image-generation response: %s", exc)
            return ""
        except OSError as exc:
            logger.warning("Could not read the OpenAI image-generation response: %s", exc)
            return ""

        images = response_data.get("data")
        if not isinstance(images, list) or not images or not isinstance(images[0], dict):
            logger.warning("OpenAI image generation returned no images.")
            return ""
        encoded = images[0].get("b64_json")
        if not isinstance(encoded, str) or not encoded:
            logger.warning("OpenAI image generation returned no base64 image data.")
            return ""
        try:
            image_bytes = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            logger.warning("OpenAI image generation returned invalid base64 image data.")
            return ""
        if not image_bytes or len(image_bytes) > 16 * 1024 * 1024:
            logger.warning("OpenAI returned an empty or oversized cover image.")
            return ""
        return f"data:image/png;base64,{encoded}"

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
