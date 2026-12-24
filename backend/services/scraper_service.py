from __future__ import annotations

import base64
import html as html_lib
import json
import os
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen


class _TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self._content_depth = 0
        self._active_link_index: int | None = None
        self.parts: list[str] = []
        self.links: list[dict[str, str]] = []
        self.meta: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "svg", "noscript", "template"}:
            self._skip_depth += 1
            return
        attributes = dict(attrs)
        if tag == "meta":
            key = attributes.get("property") or attributes.get("name")
            content = attributes.get("content")
            if key and content:
                self.meta[key.lower()] = content
        if tag == "a" and attributes.get("href"):
            self.links.append({"href": attributes["href"], "text": ""})
            self._active_link_index = len(self.links) - 1
        if tag == "title":
            self._in_title = True
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "article", "main"}:
            self._content_depth += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "svg", "noscript", "template"} and self._skip_depth:
            self._skip_depth -= 1
            return
        if tag == "a":
            self._active_link_index = None
        if tag == "title":
            self._in_title = False
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "article", "main"} and self._content_depth:
            self._content_depth -= 1

    def handle_data(self, data):
        if self._skip_depth:
            return
        clean = re.sub(r"\s+", " ", data).strip()
        if not clean:
            return
        if self._in_title:
            self.title += clean
        if self._active_link_index is not None:
            current = self.links[self._active_link_index]["text"]
            self.links[self._active_link_index]["text"] = f"{current} {clean}".strip()
        elif self._content_depth and len(clean) > 24:
            self.parts.append(clean)


class ScraperService:
    def __init__(self):
        self.crawl4ai_api_key = self._secret("CRAWL4AI_API_KEY")

    def scrape_content(self, url: str) -> dict:
        if self.crawl4ai_api_key:
            _, html = self._fetch_html(url)
            return self.extract_metadata(html)

        request = Request(url, headers={"User-Agent": "RankForgeBot/0.1"})
        try:
            with urlopen(request, timeout=10) as response:
                html = response.read().decode("utf-8", errors="ignore")
        except Exception:
            html = f"<title>Sample SEO Page</title><p>{url} discusses SEO content automation, keyword research, blogging workflows, and digital marketing growth.</p>"
        return self.extract_metadata(html)

    def validate_publish_target(self, url: str) -> dict:
        normalized = self._normalize_url(url)
        if not normalized:
            return self._validation_result(
                url,
                None,
                "incorrect",
                "Enter a complete website address, for example https://example.com/blog.",
            )

        try:
            final_url, html = self._fetch_html(normalized)
        except HTTPError as exc:
            return self._validation_result(
                url,
                normalized,
                "incorrect",
                f"The website responded with HTTP {exc.code}. Check that the address is reachable.",
            )
        except (URLError, TimeoutError, ValueError):
            return self._validation_result(
                url,
                normalized,
                "incorrect",
                "The website could not be reached. Check the domain, protocol, and network access.",
            )
        except Exception:
            return self._validation_result(
                url,
                normalized,
                "incorrect",
                "The website could not be scraped safely. Try the exact blog or admin posting URL.",
            )

        page = self.extract_metadata(html)
        final_url = final_url or normalized
        image_url = urljoin(final_url, page["image"]) if page["image"] else None
        current_status = self._classify_current_url(final_url)
        if current_status == "publisher":
            return self._validation_result(
                url,
                normalized,
                "correct",
                "This looks like a CMS or admin posting area for creating blog content.",
                final_url=final_url,
                page_title=page["title"],
                image_url=image_url,
            )
        if current_status == "blog_section":
            return self._validation_result(
                url,
                normalized,
                "correct",
                "This looks like a public blog or article section for the site.",
                final_url=final_url,
                page_title=page["title"],
                image_url=image_url,
            )

        suggestion = self._find_blog_link(page["links"], final_url)
        if suggestion:
            return self._validation_result(
                url,
                normalized,
                "needs_exact_location",
                "This website is reachable, but it looks like a general page. Use the detected blog section for publishing placement.",
                final_url=final_url,
                suggested_url=suggestion,
                page_title=page["title"],
                image_url=image_url,
            )

        return self._validation_result(
            url,
            normalized,
            "needs_exact_location",
            "The website is reachable. I could not detect a dedicated blog link, so use this page or paste the exact blog section URL if you know it.",
            final_url=final_url,
            page_title=page["title"],
            image_url=image_url,
        )

    def build_publish_preview(self, article: dict) -> dict:
        target_url = article.get("suggested_post_url") or article.get("target_url")
        if not target_url:
            return self._fallback_preview(article, None)

        normalized = self._normalize_url(target_url)
        if not normalized:
            return self._fallback_preview(article, target_url)

        try:
            final_url, html = self._fetch_html(normalized)
            page = self.extract_metadata(html)
        except Exception:
            return self._fallback_preview(article, normalized)

        hostname = urlparse(final_url or normalized).netloc.removeprefix("www.")
        nav = self._navigation_links(page["links"], final_url or normalized)
        ranking = self.estimate_ranking(article)
        hero_image = article.get("image_url") or (urljoin(final_url or normalized, page["image"]) if page["image"] else "")
        return {
            "site_name": page["site_name"] or hostname.split(".")[0].title(),
            "source_title": page["title"],
            "source_url": final_url or normalized,
            "description": page["description"],
            "nav": nav,
            "hero_image": hero_image or self.generated_cover(article.get("keyword") or article.get("title") or "Blog"),
            "theme": self._theme_from_html(html),
            "ranking": ranking,
        }

    def generated_cover(self, keyword: str, descriptor: str = "") -> str:
        label = re.sub(r"\s+", " ", keyword or "New Blog").strip()[:58]
        context = re.sub(r"https?://\S+", "", descriptor or "")
        context = re.sub(r"[^A-Za-z0-9 ,&'-]+", " ", context)
        context = re.sub(r"\s+", " ", context).strip()
        context_words = " ".join(context.split()[:10]) or "Relevant topic focused coverage"
        label_words = label.split()
        first_line = []
        second_line = []
        for word in label_words:
            candidate = " ".join(first_line + [word])
            if len(candidate) <= 28 or not first_line:
                first_line.append(word)
            else:
                second_line.append(word)
        label_line_one = " ".join(first_line)[:34]
        label_line_two = " ".join(second_line)[:34]
        safe_label = html_lib.escape(label)
        safe_label_one = html_lib.escape(label_line_one)
        safe_label_two = html_lib.escape(label_line_two)
        safe_context = html_lib.escape(context_words)
        second_text = (
            f'<text x="84" y="315" fill="#ffffff" font-family="Arial, sans-serif" font-size="54" font-weight="800">{safe_label_two}</text>'
            if safe_label_two
            else ""
        )
        context_y = "382" if safe_label_two else "320"
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#0f766e"/><stop offset="1" stop-color="#164e63"/></linearGradient></defs>
<rect width="1200" height="630" fill="url(#bg)"/>
<circle cx="1050" cy="96" r="190" fill="#ffffff" opacity=".08"/>
<circle cx="1100" cy="580" r="260" fill="#ffffff" opacity=".06"/>
<rect x="82" y="390" width="980" height="22" rx="11" fill="#a7f3d0" opacity=".22"/>
<rect x="82" y="440" width="740" height="22" rx="11" fill="#67e8f9" opacity=".18"/>
<path d="M80 500 C270 360 390 520 610 360 S930 190 1140 280" fill="none" stroke="#a7f3d0" stroke-width="14" opacity=".45"/>
<text x="84" y="118" fill="#a7f3d0" font-family="Arial, sans-serif" font-size="28" font-weight="700">ARTICLE COVER</text>
<text x="84" y="245" fill="#ffffff" font-family="Arial, sans-serif" font-size="60" font-weight="800">{safe_label_one or safe_label}</text>
{second_text}
<text x="84" y="{context_y}" fill="#d1fae5" font-family="Arial, sans-serif" font-size="28">{safe_context}</text>
</svg>"""
        encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
        return f"data:image/svg+xml;base64,{encoded}"

    def embedded_cover(self, image_url: str | None, keyword: str, descriptor: str = "") -> str:
        if image_url and image_url.startswith("data:image/"):
            return image_url
        if image_url and image_url.startswith(("http://", "https://")):
            try:
                request = Request(image_url, headers={"User-Agent": "RankForgeBot/0.1"})
                with urlopen(request, timeout=10) as response:
                    mime_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
                    image_bytes = response.read(8 * 1024 * 1024 + 1)
                    if mime_type.startswith("image/") and len(image_bytes) <= 8 * 1024 * 1024:
                        encoded = base64.b64encode(image_bytes).decode("ascii")
                        return f"data:{mime_type};base64,{encoded}"
            except Exception:
                pass
        return self.generated_cover(keyword, descriptor)

    def downloadable_image(self, article: dict) -> tuple[bytes, str, str]:
        image_url = article.get("image_url") or self.generated_cover(article.get("keyword") or article.get("title") or "Blog")
        if image_url.startswith("data:"):
            try:
                header, encoded = image_url.split(",", 1)
                mime_type = header.split(";", 1)[0].removeprefix("data:") or "image/svg+xml"
                extension = self._image_extension(mime_type)
                return base64.b64decode(encoded), mime_type, extension
            except Exception:
                pass

        if image_url.startswith(("http://", "https://")):
            try:
                request = Request(image_url, headers={"User-Agent": "RankForgeBot/0.1"})
                with urlopen(request, timeout=10) as response:
                    mime_type = response.headers.get("content-type", "image/jpeg").split(";", 1)[0]
                    if mime_type.startswith("image/"):
                        return response.read(), mime_type, self._image_extension(mime_type)
            except Exception:
                pass

        fallback = self.generated_cover(article.get("keyword") or article.get("title") or "Blog")
        encoded = fallback.split(",", 1)[1]
        return base64.b64decode(encoded), "image/svg+xml", "svg"

    def image_data_url(self, article: dict) -> str:
        image_bytes, mime_type, _ = self.downloadable_image(article)
        return f"data:{mime_type};base64,{base64.b64encode(image_bytes).decode('ascii')}"

    def extract_metadata(self, html: str) -> dict:
        parser = _TextParser()
        parser.feed(html)
        text = " ".join(parser.parts)
        return {
            "title": parser.title or "Untitled page",
            "text": text[:12000] or "SEO content, keyword research, publishing, analytics, and marketing automation.",
            "links": parser.links[:200],
            "description": parser.meta.get("description") or parser.meta.get("og:description") or "",
            "site_name": parser.meta.get("og:site_name") or "",
            "image": parser.meta.get("og:image") or parser.meta.get("twitter:image") or "",
        }

    def get_page_title(self, url: str) -> str:
        return self.scrape_content(url)["title"]

    def estimate_ranking(self, article: dict) -> dict:
        keyword = (article.get("keyword") or "").lower().strip()
        content = article.get("content") or ""
        title = article.get("title") or ""
        words = re.findall(r"\b[\w'-]+\b", content)
        headings = len(re.findall(r"^##?\s+", content, flags=re.MULTILINE))
        keyword_hits = content.lower().count(keyword) if keyword else 0
        target_bonus = 8 if article.get("target_url_status") in {"correct", "needs_exact_location"} else 0
        length_score = min(28, len(words) // 35)
        heading_score = min(16, headings * 4)
        keyword_score = min(18, keyword_hits * 3)
        title_score = 10 if keyword and keyword in title.lower() else 4
        projected_score = min(96, 38 + length_score + heading_score + keyword_score + title_score + target_bonus)
        baseline_score = max(24, projected_score - 24 - min(12, headings * 2))
        before_rank = max(8, 78 - baseline_score)
        after_rank = max(1, 84 - projected_score)
        return {
            "baseline_score": baseline_score,
            "projected_score": projected_score,
            "before_rank": before_rank,
            "after_rank": after_rank,
            "lift": projected_score - baseline_score,
            "summary": "Estimated improvement based on content depth, headings, keyword placement, and blog-section fit.",
        }

    def _fetch_html(self, url: str) -> tuple[str, str]:
        if self.crawl4ai_api_key:
            body = json.dumps(
                {
                    "url": url,
                    "format": "both",
                    "parse": ["links", "metadata"],
                    "timeout": 45,
                    "max_chars": 200000,
                }
            ).encode("utf-8")
            request = Request(
                "https://api.crawl4ai.com/tools/scrape",
                data=body,
                headers={
                    "x-api-key": self.crawl4ai_api_key,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": "RankForge/0.1",
                },
            )
            try:
                with urlopen(request, timeout=55) as response:
                    result = json.loads(response.read().decode("utf-8"))
            except HTTPError as exc:
                raise RuntimeError(f"Crawl4AI returned HTTP {exc.code} while scraping the website.") from exc
            except (URLError, TimeoutError) as exc:
                raise RuntimeError("Could not connect to Crawl4AI while scraping the website.") from exc
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise RuntimeError("Crawl4AI returned an invalid response.") from exc

            if result.get("error"):
                message = result.get("message") or "The Crawl4AI request failed."
                raise RuntimeError(f"Crawl4AI error: {message}")
            data = result.get("data") or result
            html = data.get("html")
            if not isinstance(html, str) or not html.strip():
                raise RuntimeError("Crawl4AI did not return HTML for the requested website.")
            return data.get("url") or url, html

        request = Request(url, headers={"User-Agent": "RankForgeBot/0.1"})
        with urlopen(request, timeout=10) as response:
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                raise ValueError("URL did not return HTML")
            return response.geturl(), response.read().decode("utf-8", errors="ignore")

    def _secret(self, name: str) -> str | None:
        value = os.getenv(name)
        if value:
            return value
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
                    return raw_value.strip().strip('"').strip("'")
        except OSError:
            return None
        return None

    def _normalize_url(self, url: str) -> str | None:
        candidate = (url or "").strip()
        if not candidate:
            return None
        if not re.match(r"^https?://", candidate, re.IGNORECASE):
            candidate = f"https://{candidate}"
        parsed = urlparse(candidate)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or "." not in parsed.netloc:
            return None
        return candidate

    def _classify_current_url(self, url: str) -> str | None:
        parsed = urlparse(url)
        path = parsed.path.lower()
        full = f"{path}?{parsed.query.lower()}"
        publisher_markers = (
            "/wp-admin/post-new.php",
            "/wp-admin/edit.php",
            "/wp-login.php",
            "/ghost/#/editor/post",
            "/ghost",
            "/admin/posts",
            "/admin/articles",
            "/admin/content",
            "/dashboard/posts",
            "/dashboard/articles",
            "/posts/new",
            "/articles/new",
            "/blog/new",
        )
        if any(marker in full for marker in publisher_markers):
            return "publisher"

        segments = {segment for segment in path.split("/") if segment}
        blog_markers = {"blog", "blogs", "article", "articles", "news", "insights", "resources"}
        if segments & blog_markers:
            return "blog_section"
        return None

    def _find_blog_link(self, links: list[dict[str, str]], base_url: str) -> str | None:
        blog_words = ("blog", "blogs", "article", "articles", "news", "insights", "resources")
        scored: list[tuple[int, str]] = []
        base_domain = urlparse(base_url).netloc.lower().removeprefix("www.")
        for link in links:
            href = link.get("href", "")
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            absolute = urljoin(base_url, href)
            parsed = urlparse(absolute)
            if parsed.scheme not in {"http", "https"}:
                continue
            link_domain = parsed.netloc.lower().removeprefix("www.")
            if link_domain != base_domain:
                continue
            haystack = f"{parsed.path.lower()} {link.get('text', '').lower()}"
            matched = [word for word in blog_words if re.search(rf"\b{re.escape(word)}\b", haystack)]
            if matched:
                score = 2 if any(word in parsed.path.lower() for word in matched) else 1
                scored.append((score, absolute))
        if not scored:
            return None
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[0][1]

    def _navigation_links(self, links: list[dict[str, str]], base_url: str) -> list[str]:
        output: list[str] = []
        base_domain = urlparse(base_url).netloc.lower().removeprefix("www.")
        for link in links:
            text = re.sub(r"\s+", " ", link.get("text", "")).strip()
            href = link.get("href", "")
            if not text or len(text) > 28 or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            absolute = urljoin(base_url, href)
            domain = urlparse(absolute).netloc.lower().removeprefix("www.")
            if domain != base_domain:
                continue
            if text.lower() not in {item.lower() for item in output}:
                output.append(text)
            if len(output) == 5:
                break
        return output or ["Home", "Projects", "Blog", "Contact"]

    def _theme_from_html(self, html: str) -> dict:
        colors = re.findall(r"#[0-9a-fA-F]{6}\b", html)
        preferred = [color for color in colors if color.lower() not in {"#ffffff", "#000000"}]
        accent = preferred[0] if preferred else "#0f766e"
        font_match = re.search(r"font-family\s*:\s*([^;}{]+)", html, flags=re.IGNORECASE)
        font_family = font_match.group(1).strip()[:160] if font_match else "Inter, Arial, sans-serif"
        alignment = "center" if re.search(r"text-align\s*:\s*center", html, flags=re.IGNORECASE) else "left"
        dark = "#1f2933"
        return {
            "accent": accent,
            "text": dark,
            "background": "#ffffff",
            "soft": "#f5f7f2",
            "font_family": font_family,
            "alignment": alignment,
        }

    def _fallback_preview(self, article: dict, target_url: str | None) -> dict:
        hostname = urlparse(target_url or "").netloc.removeprefix("www.") if target_url else "Target website"
        return {
            "site_name": hostname.split(".")[0].title() if hostname else "Target Website",
            "source_title": article.get("title") or "Blog preview",
            "source_url": target_url,
            "description": "",
            "nav": ["Home", "Projects", "Blog", "Contact"],
            "hero_image": article.get("image_url") or self.generated_cover(article.get("keyword") or article.get("title") or "Blog"),
            "theme": {
                "accent": "#0f766e",
                "text": "#1f2933",
                "background": "#ffffff",
                "soft": "#f5f7f2",
                "font_family": "Inter, Arial, sans-serif",
                "alignment": "left",
            },
            "ranking": self.estimate_ranking(article),
        }

    def _image_extension(self, mime_type: str) -> str:
        return {
            "image/gif": "gif",
            "image/jpeg": "jpg",
            "image/png": "png",
            "image/svg+xml": "svg",
            "image/webp": "webp",
        }.get(mime_type.lower(), "jpg")

    def _validation_result(
        self,
        input_url: str,
        normalized_url: str | None,
        status: str,
        message: str,
        *,
        final_url: str | None = None,
        suggested_url: str | None = None,
        page_title: str | None = None,
        image_url: str | None = None,
    ) -> dict:
        return {
            "input_url": input_url,
            "normalized_url": normalized_url,
            "final_url": final_url,
            "status": status,
            "is_valid": status != "incorrect",
            "suggested_url": suggested_url,
            "page_title": page_title,
            "image_url": image_url,
            "message": message,
        }
