from __future__ import annotations

import base64
import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit


logger = logging.getLogger(__name__)


class BlogImageFinder:
    SCRIPT_PATH = Path(__file__).with_name("blog_image_finder") / "find_image.py"
    PROVIDERS = "pexels,pixabay,openverse,wikimedia"
    MAX_IMAGE_BYTES = 16 * 1024 * 1024

    def __init__(self) -> None:
        self.backend_dir = Path(__file__).resolve().parents[1]

    def find_cover(
        self,
        title: str,
        keyword: str,
        article_summary: str,
        supporting_keywords: list[str],
        site_id: str,
    ) -> dict | None:
        if not self.SCRIPT_PATH.is_file():
            logger.error("The vendored blog image finder script is missing: %s", self.SCRIPT_PATH)
            return None

        queries = self._queries(title, keyword, article_summary, supporting_keywords)
        if not queries:
            return None

        with tempfile.TemporaryDirectory(prefix="rankforge-cover-") as output_dir:
            command = [
                sys.executable,
                str(self.SCRIPT_PATH),
                "pick",
                "--download",
                "--out",
                output_dir,
                "--name",
                "rankforge-cover",
                "--site",
                site_id,
                "--providers",
                self.PROVIDERS,
                "--license",
                "no-credit",
                "--min-width",
                "1200",
                "--width",
                "1600",
                "--ratio",
                "16:9",
                "--format",
                "webp",
            ]
            judge_key = self._provider_key("OPENROUTER_API_KEY")
            if judge_key:
                command.extend((
                    "--judge",
                    "--judge-min",
                    "8",
                    "--context",
                    " ".join((title, keyword, article_summary)),
                ))
            for query in queries:
                command.extend(("-q", query))

            try:
                result = subprocess.run(
                    command,
                    cwd=self.SCRIPT_PATH.parent,
                    env=self._environment(),
                    capture_output=True,
                    check=False,
                    text=True,
                    timeout=120,
                )
            except subprocess.TimeoutExpired:
                logger.warning("The blog image finder timed out while searching for a cover.")
                return None
            except OSError as exc:
                logger.warning("Could not run the blog image finder: %s", exc)
                return None

            try:
                payload = json.loads(result.stdout)
            except (json.JSONDecodeError, TypeError):
                logger.warning("The blog image finder returned an invalid response (exit code %s).", result.returncode)
                return None
            if result.returncode != 0 or not isinstance(payload, dict) or not payload.get("ok"):
                logger.info("The blog image finder found no usable cover image.")
                return None

            saved = payload.get("saved")
            image = payload.get("image")
            if not isinstance(saved, dict) or not isinstance(image, dict):
                logger.warning("The blog image finder response is missing image details.")
                return None

            metadata = self._metadata(image)
            judged_fit = metadata.get("judge_fit")
            if not (isinstance(judged_fit, (int, float)) and judged_fit >= 8) and not self._text_matches_topic(
                image.get("text"), keyword
            ):
                logger.info(
                    "Rejected an image finder result with no topic match in its title or tags for '%s'.",
                    keyword[:100],
                )
                return None

            try:
                image_path = Path(saved["file"]).resolve(strict=True)
                image_path.relative_to(Path(output_dir).resolve())
                with image_path.open("rb") as image_file:
                    image_bytes = image_file.read(self.MAX_IMAGE_BYTES + 1)
            except (KeyError, OSError, ValueError) as exc:
                logger.warning("Could not safely read the blog image finder output: %s", exc)
                return None
            if not image_bytes or len(image_bytes) > self.MAX_IMAGE_BYTES:
                logger.warning("The blog image finder returned an empty or oversized cover image.")
                return None

            mime_type = self._mime_type(image_bytes)
            if not mime_type:
                logger.warning("The blog image finder returned an unsupported image format.")
                return None

            return {
                "image_url": f"data:{mime_type};base64,{base64.b64encode(image_bytes).decode('ascii')}",
                "image_metadata": metadata,
                "image_alt": f"Cover photo for {title or keyword}",
            }

    def _environment(self) -> dict[str, str]:
        inherited_names = (
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "HOME",
            "USERPROFILE",
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "ALL_PROXY",
            "NO_PROXY",
            "SSL_CERT_FILE",
            "SSL_CERT_DIR",
        )
        environment = {name: os.environ[name] for name in inherited_names if os.environ.get(name)}
        environment["BIF_LEDGER"] = str(self.backend_dir / ".data" / "blog_image_finder_used.jsonl")
        for name in ("PEXELS_API_KEY", "PIXABAY_API_KEY"):
            value = self._provider_key(name)
            if value:
                environment[name] = value
        openrouter_key = self._provider_key("OPENROUTER_API_KEY")
        if openrouter_key:
            environment["BIF_JUDGE_URL"] = "https://openrouter.ai/api/v1"
            environment["BIF_JUDGE_KEY"] = openrouter_key
            environment["BIF_JUDGE_MODEL"] = (
                self._provider_key("OPENROUTER_IMAGE_JUDGE_MODEL") or "openai/gpt-4o-mini"
            )
        return environment

    def _provider_key(self, name: str) -> str | None:
        if os.environ.get(name):
            return os.environ[name]
        env_file = self.backend_dir / ".env"
        if not env_file.is_file():
            return None
        for line in env_file.read_text(encoding="utf-8").splitlines():
            clean = line.strip()
            if not clean or clean.startswith("#") or "=" not in clean:
                continue
            key, value = clean.split("=", 1)
            if key.strip() == name:
                return value.strip().strip('"').strip("'") or None
        return None

    def _queries(
        self,
        title: str,
        keyword: str,
        article_summary: str,
        supporting_keywords: list[str],
    ) -> list[str]:
        candidates = [title, keyword, article_summary, *supporting_keywords[:2]]
        queries: list[str] = []
        for candidate in candidates:
            if not isinstance(candidate, str):
                continue
            query = " ".join(candidate.split())[:120]
            if query and query.casefold() not in {item.casefold() for item in queries}:
                queries.append(query)
            if len(queries) == 3:
                break
        return queries

    def _metadata(self, image: dict) -> dict:
        metadata = {
            name: image.get(name)
            for name in ("provider", "id", "author", "license", "attribution", "usage", "width", "height", "text")
            if isinstance(image.get(name), (str, int, float, bool))
        }
        judge = image.get("judge")
        if isinstance(judge, dict) and isinstance(judge.get("fit"), (int, float)):
            metadata["judge_fit"] = judge["fit"]
            if isinstance(judge.get("reason"), str):
                metadata["judge_reason"] = judge["reason"][:240]
        for name in ("source_url", "license_url", "author_url"):
            value = image.get(name)
            if isinstance(value, str):
                try:
                    if urlsplit(value).scheme == "https":
                        metadata[name] = value[:2000]
                except ValueError:
                    continue
        return metadata

    def _text_matches_topic(self, image_text: object, keyword: str) -> bool:
        if not isinstance(image_text, str) or not image_text.strip():
            return False

        ignored = {"best", "buy", "guide", "how", "new", "online", "top", "use", "using", "with", "for", "the"}
        topic_words = {
            word[:-1] if len(word) > 4 and word.endswith("s") else word
            for word in re.findall(r"[a-z0-9]+", keyword.casefold())
            if len(word) > 2 and word not in ignored
        }
        image_words = {
            word[:-1] if len(word) > 4 and word.endswith("s") else word
            for word in re.findall(r"[a-z0-9]+", image_text.casefold())
        }
        return bool(topic_words & image_words)

    def _mime_type(self, image_bytes: bytes) -> str | None:
        if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if image_bytes.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if image_bytes.startswith((b"GIF87a", b"GIF89a")):
            return "image/gif"
        if image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP":
            return "image/webp"
        return None
