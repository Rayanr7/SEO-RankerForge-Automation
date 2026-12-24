from __future__ import annotations

import os
import json
import logging
import re
from collections import Counter
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


logger = logging.getLogger(__name__)


class GeminiService:
    ARTICLE_WORD_COUNTS = {"Short": 200, "Medium": 350, "Long": 600}

    def __init__(self):
        self.openrouter_api_key = self._secret("OPENROUTER_API_KEY")
        self.openrouter_model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
        self.groq_api_key = self._secret("GROQ_API_KEY")
        self.groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        self.xai_api_key = self._secret("XAI_API_KEY") or self._secret("GROK_API_KEY")
        self.grok_model = os.getenv("XAI_MODEL", "grok-4.7")
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        if self.api_key:
            try:
                from google import genai

                self.client = genai.Client(api_key=self.api_key)
            except Exception:
                self.client = None

    def generate_article(
        self,
        keyword: str,
        tone: str = "Professional",
        length: str = "Medium",
        website_context: str = "",
        content_plan: dict | None = None,
        research_context: str = "",
    ) -> dict:
        target_words = self.ARTICLE_WORD_COUNTS.get(length, self.ARTICLE_WORD_COUNTS["Medium"])
        plan = content_plan or {}
        outline = "\n".join(f"- {item}" for item in (plan.get("outline") or [])[:6])
        supporting_keywords = ", ".join((plan.get("supporting_keywords") or [])[:8])
        context_block = "\n".join(
            part
            for part in [
                f"Primary topic: {keyword}",
                f"Supporting keywords: {supporting_keywords}" if supporting_keywords else "",
                f"Required outline:\n{outline}" if outline else "",
                f"Research context:\n{research_context[:1600]}" if research_context else "",
                f"Website context:\n{website_context[:3000]}" if website_context else "",
            ]
            if part
        )
        prompt = (
            f"Write an SEO optimized blog article in a {tone.lower()} tone. Primary keyword: {keyword}. "
            f"The visible article body must be exactly {target_words} words. Start with one compelling title "
            "on its own line, then write a useful topic-focused body with natural Markdown headings. "
            "Every section must directly answer the primary topic and include concrete details from the provided context when available. "
            "Write for a reader who searched for the topic, not for an SEO editor. "
            "Use the outline as the article structure, but make the headings natural. "
            "Use the website context to make the examples, angle, and topic framing relevant to the target site. "
            "Do not switch to a different product, industry, keyword, audience, or generic SEO automation advice. "
            "Do not include a meta description, a recommended workflow section, an optimization checklist, "
            "or a conclusion section. "
            "Return only the title and visible blog body."
        )
        if context_block:
            prompt += f"\n\nArticle brief:\n{context_block}"
        openrouter_text = self._openrouter_complete(prompt, max_tokens=2200)
        if openrouter_text:
            return self._normalize_article(
                openrouter_text,
                keyword,
                tone,
                length,
                "openrouter",
                website_context=website_context,
                content_plan=content_plan,
            )
        try:
            grok_text = self._grok_complete(prompt, max_output_tokens=2200)
        except RuntimeError as exc:
            logger.warning("Grok article generation failed; trying fallback providers: %s", exc)
            grok_text = ""
        if grok_text:
            return self._normalize_article(
                grok_text,
                keyword,
                tone,
                length,
                "grok",
                website_context=website_context,
                content_plan=content_plan,
            )
        groq_text = self._groq_complete(prompt, max_tokens=2200)
        if groq_text:
            return self._normalize_article(
                groq_text,
                keyword,
                tone,
                length,
                "groq",
                website_context=website_context,
                content_plan=content_plan,
            )
        if self.client:
            try:
                response = self.client.models.generate_content(model="gemini-1.5-flash", contents=prompt)
                return self._normalize_article(
                    response.text,
                    keyword,
                    tone,
                    length,
                    "gemini",
                    website_context=website_context,
                    content_plan=content_plan,
                )
            except Exception:
                pass
        return self._fallback_article(keyword, tone, length, website_context=website_context, content_plan=content_plan)

    def generate_keywords(self, content: str, source_url: str = "", count: int = 20) -> list[dict]:
        count = max(1, min(count, 100))
        prompt = (
            f"Suggest exactly {count} SEO keywords from this webpage content. "
            "Choose them carefully for the product category by considering current market demand patterns, "
            "buyer intent, commercial usefulness, long-tail opportunity, and low-to-medium competition. "
            "Avoid generic filler. Return one keyword per line in this exact format: "
            "keyword | intent | trend score 1-100 | short market signal.\n\n"
            + content[:8000]
        )
        openrouter_text = self._openrouter_complete(prompt, max_tokens=1800)
        if openrouter_text:
            parsed = self._parse_keywords(openrouter_text, count)
            if len(parsed) >= count:
                return parsed[:count]
        groq_text = self._groq_complete(prompt, max_tokens=1800)
        if groq_text:
            parsed = self._parse_keywords(groq_text, count)
            if len(parsed) >= count:
                return parsed[:count]
        if self.client:
            try:
                response = self.client.models.generate_content(model="gemini-1.5-flash", contents=prompt)
                parsed = self._parse_keywords(response.text, count)
                if len(parsed) >= count:
                    return parsed[:count]
            except Exception:
                pass
        return self._fallback_keywords(content, source_url, count)

    def generate_cover_label(
        self,
        title: str,
        keyword: str,
        website_context: str = "",
        *,
        article_summary: str = "",
        supporting_keywords: list[str] | None = None,
    ) -> str:
        support = ", ".join((supporting_keywords or [])[:5])
        prompt = (
            "Create a short visual cover label for an SEO blog image. "
            "Use the article title, primary keyword, article summary, supporting keywords, and website context. "
            "The label must clearly name the article topic, not a generic blog category. "
            "Return only 3 to 7 plain words, no punctuation, no quotes.\n\n"
            f"Article title: {title}\nKeyword: {keyword}\nArticle summary: {article_summary[:1200]}\n"
            f"Supporting keywords: {support}\nWebsite context: {website_context[:1200]}"
        )
        label_text = self._openrouter_complete(prompt, max_tokens=80)
        if not label_text:
            label_text = self._groq_complete(prompt, max_tokens=80)
        if not label_text:
            return self._fallback_cover_label(title, keyword)
        label = re.sub(r"[^A-Za-z0-9 &-]+", " ", label_text).strip()
        label = re.sub(r"\s+", " ", label)
        words = label.split()
        label = " ".join(words[:7])
        if not self._shares_topic_terms(label, keyword):
            return self._fallback_cover_label(title, keyword)
        return label

    def analyze_seo(self, content: str) -> dict:
        words = re.findall(r"[A-Za-z][A-Za-z0-9-]+", content)
        headings = len(re.findall(r"^#+\s", content, flags=re.MULTILINE))
        return {
            "word_count": len(words),
            "headings": headings,
            "readability": "Good" if len(words) >= 500 and headings >= 3 else "Needs more depth",
        }

    def _openrouter_complete(self, prompt: str, max_tokens: int = 1200) -> str:
        if not self.openrouter_api_key:
            return ""
        body = {
            "model": self.openrouter_model,
            "messages": [
                {"role": "system", "content": "You are RankForge, a precise SEO content assistant. Follow output format instructions exactly."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.35,
            "max_tokens": max_tokens,
        }
        request = Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.openrouter_api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "RankForge/0.1",
            },
        )
        try:
            with urlopen(request, timeout=90) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            try:
                error_data = json.loads(exc.read().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                error_data = {}
            provider_error = error_data.get("error")
            if isinstance(provider_error, dict):
                detail = provider_error.get("message")
            elif isinstance(provider_error, str):
                detail = provider_error
            else:
                detail = error_data.get("message")
            detail = detail.strip()[:240] if isinstance(detail, str) else ""
            logger.warning(
                "OpenRouter completion returned HTTP %s%s.",
                exc.code,
                f": {detail}" if detail else "",
            )
            return ""
        except (URLError, TimeoutError) as exc:
            logger.warning("Could not connect to OpenRouter: %s", exc)
            return ""
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            logger.warning("OpenRouter returned an invalid response: %s", exc)
            return ""
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            logger.warning("OpenRouter returned no completion choices.")
            return ""
        message = choices[0].get("message")
        text = message.get("content") if isinstance(message, dict) else None
        if not isinstance(text, str) or not text.strip():
            logger.warning("OpenRouter returned an empty completion.")
            return ""
        return text.strip()

    def _fallback_article(
        self,
        keyword: str,
        tone: str,
        length: str,
        *,
        website_context: str = "",
        content_plan: dict | None = None,
    ) -> dict:
        title = f"{keyword.title()}: A Practical Guide"
        plan = content_plan or {}
        supporting = ", ".join((plan.get("supporting_keywords") or [])[:4])
        context_sentence = (
            f" The target context points to {self._short_context_phrase(website_context)}, so the examples stay tied to that audience."
            if website_context
            else ""
        )
        supporting_sentence = f" Related search themes include {supporting}." if supporting else ""
        outline_sections = self._fallback_outline_sections(keyword, plan.get("outline") or [])
        sections = outline_sections or [
            f"""
## Understanding {keyword.title()}
{keyword} deserves a clear explanation because people usually search for it when they want to make a better decision, solve a practical problem, or understand their options. This {tone.lower()} guide focuses on {keyword} itself and highlights the details that matter most when getting started.{context_sentence}{supporting_sentence}""",
            """
## Start With Your Main Goal
Begin by defining the result you want. A clear goal makes it easier to compare options, avoid distractions, and choose an approach that fits your actual needs. Consider your priorities, the time available, and the level of effort you can maintain consistently.""",
            f"""
## What To Look For
When exploring {keyword}, focus on quality, suitability, and long-term value. Look beyond the first impression and ask whether each option addresses your main goal clearly. Useful choices should be easy to understand, realistic to apply, and supported by details that help you compare alternatives confidently.""",
            """
## Make An Informed Choice
Good decisions come from balancing benefits with practical limits. Compare the strongest options, review the details carefully, and pay attention to the factors that affect your everyday experience. The best choice is usually the one that remains useful after the initial excitement has passed.""",
            """
## Avoid Common Mistakes
Rushing into a decision often creates unnecessary work later. Avoid choosing based on a single feature, an unclear promise, or a short-term trend. Take a moment to verify the important details and make sure the option you select matches the result you actually want.""",
            """
## Get More Value Over Time
A thoughtful approach improves with use. Notice what works, what feels difficult, and where a small adjustment could create a better result. Regular review helps you refine your choices and invest your time in the parts that provide the greatest value.""",
            """
## Practical Next Steps
Start with one simple action, review the result, and build from there. A measured approach makes it easier to learn without adding unnecessary complexity. Once the basics are working well, you can expand gradually and make decisions with more confidence.""",
        ]
        if outline_sections and sections:
            sections[0] = f"{sections[0].rstrip()}{context_sentence}{supporting_sentence}"
        section_counts = {"Short": 2, "Medium": 4, "Long": 7}
        content = "\n\n".join(sections[:section_counts.get(length, 4)])
        target_words = self.ARTICLE_WORD_COUNTS.get(length, self.ARTICLE_WORD_COUNTS["Medium"])
        return {"title": title, "content": self._fit_word_count(content, target_words, keyword), "generation_source": "offline_fallback"}

    def _normalize_article(
        self,
        text: str,
        keyword: str,
        tone: str,
        length: str,
        source: str = "ai",
        *,
        website_context: str = "",
        content_plan: dict | None = None,
    ) -> dict:
        lines = [line.rstrip() for line in (text or "").strip().splitlines()]
        first_line = next((line for line in lines if line.strip()), "")
        title = re.sub(r"^#+\s*", "", first_line).strip()[:120] or f"{keyword.title()}: A Practical SEO Growth Guide"
        if first_line:
            lines.remove(first_line)
        content = self._strip_hidden_sections("\n".join(lines))
        if not content.strip():
            return self._fallback_article(keyword, tone, length, website_context=website_context, content_plan=content_plan)
        if not self._shares_topic_terms(f"{title}\n{content}", keyword):
            return self._fallback_article(keyword, tone, length, website_context=website_context, content_plan=content_plan)
        target_words = self.ARTICLE_WORD_COUNTS.get(length, self.ARTICLE_WORD_COUNTS["Medium"])
        return {"title": title, "content": self._fit_word_count(content, target_words, keyword), "generation_source": source}

    def _groq_complete(self, prompt: str, max_tokens: int = 1200) -> str:
        if not self.groq_api_key:
            return ""
        body = {
            "model": self.groq_model,
            "messages": [
                {"role": "system", "content": "You are RankForge, a precise SEO content assistant. Follow output format instructions exactly."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.35,
            "max_tokens": max_tokens,
        }
        request = Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.groq_api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "RankForge/0.1",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            try:
                error_data = json.loads(exc.read().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                error_data = {}
            provider_error = error_data.get("error")
            if isinstance(provider_error, dict):
                detail = provider_error.get("message")
            elif isinstance(provider_error, str):
                detail = provider_error
            else:
                detail = error_data.get("message")
            detail = detail.strip()[:240] if isinstance(detail, str) else ""
            logger.warning(
                "Groq completion returned HTTP %s%s.",
                exc.code,
                f": {detail}" if detail else "",
            )
            return ""
        except (URLError, TimeoutError) as exc:
            logger.warning("Could not connect to Groq: %s", exc)
            return ""
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            logger.warning("Groq returned an invalid response: %s", exc)
            return ""
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            logger.warning("Groq returned no completion choices.")
            return ""
        message = choices[0].get("message")
        text = message.get("content") if isinstance(message, dict) else None
        if not isinstance(text, str) or not text.strip():
            logger.warning("Groq returned an empty completion.")
            return ""
        return text.strip()

    def _grok_complete(self, prompt: str, max_output_tokens: int = 1200) -> str:
        if not self.xai_api_key:
            return ""
        body = {
            "model": self.grok_model,
            "input": [
                {
                    "role": "system",
                    "content": "You are RankForge, a precise SEO content assistant. Follow output format instructions exactly.",
                },
                {"role": "user", "content": prompt},
            ],
            "max_output_tokens": max_output_tokens,
            "store": False,
        }
        request = Request(
            "https://api.grok.com/v1/responses",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.xai_api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "RankForge/0.1",
            },
        )
        try:
            with urlopen(request, timeout=90) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            try:
                error_data = json.loads(exc.read().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                error_data = {}
            provider_error = error_data.get("error")
            if isinstance(provider_error, dict):
                detail = provider_error.get("message")
            elif isinstance(provider_error, str):
                detail = provider_error
            else:
                detail = error_data.get("message")
            detail = detail.strip()[:240] if isinstance(detail, str) else ""
            message = f"Grok API returned HTTP {exc.code} while generating the article"
            if detail:
                message += f": {detail}"
            raise RuntimeError(f"{message}.") from exc
        except (URLError, TimeoutError) as exc:
            raise RuntimeError("Could not connect to the Grok API while generating the article.") from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise RuntimeError("Grok API returned an invalid response.") from exc

        text = data.get("output_text")
        if not isinstance(text, str):
            text_parts = []
            for item in data.get("output", []):
                for content in item.get("content", []):
                    if content.get("type") == "output_text" and isinstance(content.get("text"), str):
                        text_parts.append(content["text"])
            text = "\n".join(text_parts)
        if not text.strip():
            raise RuntimeError("Grok API returned no article text.")
        return text.strip()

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
        except Exception:
            return None
        return None

    def _strip_hidden_sections(self, content: str) -> str:
        hidden = {"meta description", "recommended workflow", "optimization checklist", "conclusion"}
        output: list[str] = []
        skipping_level: int | None = None
        for line in content.splitlines():
            heading = re.match(r"^(#{1,6})\s+(.+?)\s*$", line.strip())
            if heading:
                level = len(heading.group(1))
                name = re.sub(r"[^a-z ]", "", heading.group(2).lower()).strip()
                if skipping_level is not None and (skipping_level == 0 or level <= skipping_level):
                    skipping_level = None
                if name in hidden:
                    skipping_level = level
                    continue
            else:
                name = re.sub(r"[^a-z ]", "", line.lower()).strip()
                if name in hidden:
                    skipping_level = 0
                    continue
            if skipping_level is None:
                output.append(line)
        return "\n".join(output).strip()

    def clean_article_content(self, content: str) -> str:
        return self._strip_hidden_sections(content)

    def _fit_word_count(self, content: str, target_words: int, keyword: str) -> str:
        content = self._strip_hidden_sections(content).strip()
        current_words = self._word_count(content)
        if current_words > target_words:
            content = self._truncate_markdown(content, target_words)
            current_words = self._word_count(content)

        fillers = [
            f"A careful approach to {keyword} makes each next step easier to understand and apply.",
            f"Taking time to compare the details helps you get more value from {keyword}.",
            "Small, informed adjustments often create better results than rushed changes.",
            "Clear priorities make it easier to choose a useful and realistic next step.",
        ]
        filler_index = 0
        while current_words < target_words:
            remaining = target_words - current_words
            filler = fillers[filler_index % len(fillers)]
            filler_words = self._word_count(filler)
            if remaining <= 15 or filler_words > remaining - 3:
                addition = self._exact_closing_text(remaining)
            else:
                addition = filler
                filler_index += 1
            content = f"{content}\n\n{addition}".strip()
            current_words = self._word_count(content)
        return content

    def _truncate_markdown(self, content: str, target_words: int) -> str:
        output: list[str] = []
        remaining = target_words
        for line in content.splitlines():
            words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", line)
            if not words:
                if output and output[-1]:
                    output.append("")
                continue
            if len(words) <= remaining:
                output.append(line.strip())
                remaining -= len(words)
                continue
            break
        return "\n".join(output).strip()

    def _exact_closing_text(self, words: int) -> str:
        phrases = {
            1: "Improve.",
            2: "Keep improving.",
            3: "Keep improving steadily.",
            4: "Keep the article useful.",
            5: "Keep the article useful today.",
            6: "Keep the article useful for readers.",
            7: "Keep the article useful for every reader.",
            8: "Keep the article useful for every interested reader.",
            9: "Keep the article useful for every interested reader today.",
            10: "Keep the article useful for every interested reader over time.",
            11: "Keep the article useful for every interested reader who needs answers.",
            12: "Keep the article useful for every interested reader who needs clear answers.",
            13: "Keep the article useful for every interested reader who needs clear practical answers.",
            14: "Keep the article useful for every interested reader who needs clear practical answers today.",
            15: "Keep the article useful for every interested reader who needs clear practical answers over time.",
        }
        if words <= 15:
            return phrases[words]
        parts: list[str] = []
        remaining = words
        while remaining > 15:
            parts.append(phrases[15])
            remaining -= 15
        if remaining:
            parts.append(phrases[remaining])
        return " ".join(parts)

    def _word_count(self, content: str) -> int:
        return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", content))

    def _topic_terms(self, keyword: str) -> set[str]:
        stop = {
            "about", "after", "best", "blog", "for", "from", "guide", "how", "into", "the", "this",
            "tips", "what", "when", "with", "your",
        }
        return {
            term.lower()
            for term in re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", keyword or "")
            if len(term) > 2 and term.lower() not in stop
        }

    def _shares_topic_terms(self, text: str, keyword: str) -> bool:
        terms = self._topic_terms(keyword)
        if not terms:
            return True
        haystack = set(re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", (text or "").lower()))
        return bool(terms & haystack)

    def _fallback_cover_label(self, title: str, keyword: str) -> str:
        seed = keyword or title or "Article Guide"
        words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", seed.title())
        return " ".join(words[:7]) or "Article Guide"

    def _short_context_phrase(self, website_context: str) -> str:
        clean = re.sub(r"https?://\S+", "", website_context or "")
        clean = re.sub(r"[^A-Za-z0-9 ,&'-]+", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        words = clean.split()
        return " ".join(words[:12]) or "the target website"

    def _fallback_outline_sections(self, keyword: str, outline: list[str]) -> list[str]:
        sections: list[str] = []
        for item in outline[:7]:
            clean = re.sub(r"\s+", " ", str(item)).strip().strip(".")
            if not clean:
                continue
            heading_words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", clean.title())
            heading = " ".join(heading_words[:8]) or keyword.title()
            sections.append(
                f"""
## {heading}
For {keyword}, this point matters because it shapes how readers compare options and decide what is useful. Focus on the specific need behind the search, then connect the advice back to the topic with practical examples, clear tradeoffs, and details that help the reader act with confidence."""
            )
        return sections

    def _parse_keywords(self, text: str, count: int = 20) -> list[dict]:
        suggestions = []
        for line in text.splitlines():
            clean = re.sub(r"^[\d\-\*\.\)\s]+", "", line).strip()
            if not clean:
                continue
            parts = [part.strip() for part in re.split(r"\s*\|\s*|\s[-:]\s", clean, maxsplit=3)]
            score = 55
            if len(parts) > 2:
                match = re.search(r"\d+", parts[2])
                if match:
                    score = max(1, min(int(match.group()), 100))
            suggestions.append(
                {
                    "keyword": parts[0][:80],
                    "intent": parts[1][:40] if len(parts) > 1 else "Informational",
                    "trend_score": score,
                    "market_signal": parts[3][:180] if len(parts) > 3 else "Selected for product relevance and search intent.",
                }
            )
            if len(suggestions) == count:
                break
        return suggestions or [
            {
                "keyword": "seo content automation",
                "intent": "Informational",
                "trend_score": 50,
                "market_signal": "Fallback keyword selected from general SEO automation demand.",
            }
        ]

    def _fallback_keywords(self, content: str, source_url: str, count: int = 20) -> list[dict]:
        count = max(1, min(count, 100))
        source_host = ""
        if "://" in source_url:
            source_host = source_url.split("://", 1)[1].split("/", 1)[0].replace("www.", "")
        domain_terms = {part for part in re.split(r"[^a-zA-Z]+", source_host.lower()) if part}
        raw_words = [w.lower().strip("-") for w in re.findall(r"[A-Za-z][A-Za-z-]{2,}", content)]
        stop = {
            "about", "after", "also", "and", "are", "background", "best", "border", "but", "color",
            "content", "cookie", "display", "for", "font", "from", "have", "height", "https", "important",
            "into", "menu", "more", "news", "our", "page", "padding", "privacy", "script", "shipping",
            "style", "that", "the", "their", "they", "this", "var", "width", "will", "with", "wp-block",
            "your",
        }
        trend_terms = {
            "natural", "organic", "sustainable", "eco", "clean", "handmade", "vegan", "ayurvedic",
            "herbal", "premium", "custom", "personalized", "private", "label", "bulk", "wholesale",
            "zero", "waste", "sensitive", "skin", "fragrance", "chemical", "free", "artisan",
            "minimal", "luxury", "wellness", "selfcare", "self-care", "gift", "subscription",
        }
        buyer_terms = {
            "buy", "best", "price", "near", "supplier", "manufacturer", "brand", "solution",
            "benefits", "review", "compare", "how", "choose", "online", "wholesale", "bulk",
        }

        words = []
        for word in raw_words:
            if word in stop or word in domain_terms:
                continue
            if "-" in word and not all(part.isalpha() and len(part) > 2 for part in word.split("-")):
                continue
            if re.search(r"(px|rem|rgb|rgba|block|color|align|webkit|margin|border|background)", word):
                continue
            words.append(word)

        phrase_counts = Counter()
        for size in (4, 3, 2):
            for index in range(0, max(len(words) - size + 1, 0)):
                phrase = " ".join(words[index:index + size])
                if len(set(phrase.split())) < size:
                    continue
                phrase_counts[phrase] += 1

        product_terms = self._product_terms(words)
        ranked_phrases = sorted(
            phrase_counts.items(),
            key=lambda item: self._keyword_seed_score(item[0], item[1], product_terms, trend_terms),
            reverse=True,
        )
        phrase_seed = [
            phrase for phrase, _ in ranked_phrases
            if self._keyword_seed_score(phrase, phrase_counts[phrase], product_terms, trend_terms) >= 4
        ]
        common = [word for word, _ in Counter(words).most_common(24) if word not in {"free", "italy", "orders", "original", "selection"}]
        seed = phrase_seed[:10] + common[:8]
        seed = seed or ["natural soap", "handmade skincare", "organic beauty products", "premium soap"]

        cleaned_seed = []
        seen_seed = set()
        for item in seed:
            normalized = re.sub(r"\s+", " ", item).strip()
            if normalized and normalized not in seen_seed:
                cleaned_seed.append(normalized)
                seen_seed.add(normalized)
            if len(cleaned_seed) == 18:
                break

        modifiers = [
            ("best {term}", "Commercial", "Buyer comparison language shows commercial research demand."),
            ("{term} benefits", "Informational", "Benefit-led searches match early product research intent."),
            ("{term} for sensitive skin", "Commercial", "Specific customer needs create stronger long-tail demand."),
            ("natural {term}", "Commercial", "Natural and clean-label product language is a strong market signal."),
            ("how to choose {term}", "How-to", "Decision-support queries often convert into product discovery."),
            ("{term} online", "Transactional", "Online purchase wording indicates direct buying intent."),
            ("{term} price", "Transactional", "Pricing searches indicate late-stage buyer interest."),
            ("premium {term}", "Commercial", "Premium positioning supports higher-value product searches."),
            ("{term} wholesale", "B2B", "Bulk and wholesale language captures business demand."),
            ("eco friendly {term}", "Commercial", "Sustainability wording reflects a recurring consumer trend."),
        ]

        phrases = []
        for index, term in enumerate(cleaned_seed):
            for modifier, intent, signal in modifiers:
                keyword = modifier.format(term=term)
                score = self._trend_score(keyword, term, index, trend_terms, buyer_terms)
                phrases.append((keyword, intent, score, signal))
        if source_url:
            phrases.append(("competitor product keyword gaps", "Research", 62, "Useful for discovering topics competitors cover but the site may not target yet."))

        phrases.sort(key=lambda item: item[2], reverse=True)
        seen = set()
        output = []
        for keyword, intent, score, signal in phrases:
            keyword = re.sub(r"\s+", " ", keyword).strip()
            if len(keyword.split()) > 7:
                continue
            if keyword not in seen:
                output.append({"keyword": keyword[:80], "intent": intent, "trend_score": score, "market_signal": signal})
                seen.add(keyword)
            if len(output) == count:
                break
        while len(output) < count:
            index = len(output) + 1
            fallback = f"{cleaned_seed[0]} market trend {index}" if cleaned_seed else f"product market trend {index}"
            output.append(
                {
                    "keyword": fallback[:80],
                    "intent": "Research",
                    "trend_score": max(35, 58 - index),
                    "market_signal": "Added to satisfy the requested keyword count with a market-research angle.",
                }
            )
        return output

    def _product_terms(self, words: list[str]) -> set[str]:
        counts = Counter(words)
        return {
            word for word, amount in counts.items()
            if amount >= 2 and len(word) > 3 and not re.search(r"(button|image|section|header|footer)", word)
        }

    def _keyword_seed_score(self, phrase: str, frequency: int, product_terms: set[str], trend_terms: set[str]) -> int:
        parts = set(phrase.split())
        score = frequency
        score += len(parts & product_terms) * 3
        score += len(parts & trend_terms) * 4
        if 2 <= len(parts) <= 4:
            score += 2
        return score

    def _trend_score(self, keyword: str, seed: str, index: int, trend_terms: set[str], buyer_terms: set[str]) -> int:
        parts = set(keyword.lower().split())
        score = 52
        score += max(0, 16 - index)
        score += min(18, len(parts & trend_terms) * 6)
        score += min(14, len(parts & buyer_terms) * 5)
        if 3 <= len(parts) <= 6:
            score += 8
        if len(seed.split()) >= 2:
            score += 4
        return max(1, min(score, 98))
