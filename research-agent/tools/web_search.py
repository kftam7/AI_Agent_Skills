"""Simple web search tool returning summarized results with sources."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

import requests
from dotenv import load_dotenv

from .base import BaseTool

_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT.parent / ".env")
load_dotenv(_ROOT / ".env")
load_dotenv()

UA = "research-agent/1.0 (educational; +https://github.com/)"


def _clean(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        value = value[1:-1].strip()
    return value


def _env_key(name: str) -> str:
    value = _clean(os.getenv(name, ""))
    if not value or value.startswith("your_"):
        return ""
    return value


def _normalize_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    if url.startswith("http://") or url.startswith("https://"):
        return url
    if url.startswith("/"):
        return urljoin("https://duckduckgo.com", url)
    return url


class WebSearchTool(BaseTool):
    """
    Best-effort public web/data lookup with source URLs.

    Order:
      1. Optional TAVILY_API_KEY / BRAVE_API_KEY (paid/free-tier APIs)
      2. Free DuckDuckGo via ``ddgs`` (no API key)
      3. DuckDuckGo Instant Answer API
      4. Wikipedia search + extracts
    """

    name = "web_search"
    description = (
        "Search the public web for recent or factual information. "
        "Returns a short summary list with source titles and URLs. "
        "Prefer short, entity-focused queries (company or topic names)."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query focused on the research topic",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum results to return (1-8)",
            },
        },
        "required": ["query"],
        "additionalProperties": False,
    }

    def run(self, **kwargs: Any) -> str:
        query = str(kwargs.get("query", "")).strip()
        if not query:
            return json.dumps({"ok": False, "error": "query is required"})
        try:
            max_results = int(kwargs.get("max_results") or 5)
        except (TypeError, ValueError):
            max_results = 5
        max_results = max(1, min(max_results, 8))

        errors: list[str] = []

        for name, fn in (
            ("tavily", self._tavily),
            ("brave", self._brave),
            ("ddgs", self._ddgs_text),
        ):
            try:
                payload = fn(query, max_results)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{name}: {exc}")
                continue
            if payload is None:
                continue  # optional backend not configured / unavailable
            if payload.get("results"):
                if errors:
                    payload["note"] = f"prior: {'; '.join(errors)}"
                return json.dumps(payload)
            errors.append(f"{name}: no hits")

        try:
            payload = self._duckduckgo(query, max_results)
            if payload.get("results"):
                return json.dumps(payload)
            errors.append("duckduckgo-instant: no hits")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"duckduckgo-instant: {exc}")

        for candidate in self._query_variants(query):
            try:
                payload = self._wikipedia_search(candidate, max_results)
                if payload.get("results"):
                    payload["note"] = (
                        f"wikipedia after: {'; '.join(errors)}; "
                        f"query_used={candidate!r}"
                    )
                    return json.dumps(payload)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"wikipedia({candidate!r}): {exc}")

        return json.dumps(
            {
                "ok": False,
                "query": query,
                "results": [],
                "error": "web_search found no results",
                "prior_errors": errors,
            }
        )

    def _tavily(self, query: str, max_results: int) -> dict[str, Any] | None:
        api_key = _env_key("TAVILY_API_KEY")
        if not api_key:
            return None
        resp = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "max_results": max_results,
                "include_answer": False,
                "search_depth": "basic",
            },
            headers={"User-Agent": UA},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        results = [
            {
                "title": (item.get("title") or "").strip() or query,
                "snippet": (item.get("content") or item.get("snippet") or "").strip()[
                    :600
                ],
                "url": (item.get("url") or "").strip(),
            }
            for item in (data.get("results") or [])
            if isinstance(item, dict) and (item.get("url") or item.get("content"))
        ]
        return {
            "ok": True,
            "query": query,
            "results": results[:max_results],
            "source": "tavily",
        }

    def _brave(self, query: str, max_results: int) -> dict[str, Any] | None:
        api_key = _env_key("BRAVE_API_KEY")
        if not api_key:
            return None
        resp = requests.get(
            "https://api.search.brave.com/res/v1/web/search",
            params={"q": query, "count": max_results},
            headers={
                "User-Agent": UA,
                "Accept": "application/json",
                "X-Subscription-Token": api_key,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        web = (data.get("web") or {}).get("results") or []
        results = [
            {
                "title": (item.get("title") or "").strip() or query,
                "snippet": (item.get("description") or "").strip()[:600],
                "url": (item.get("url") or "").strip(),
            }
            for item in web
            if isinstance(item, dict) and item.get("url")
        ]
        return {
            "ok": True,
            "query": query,
            "results": results[:max_results],
            "source": "brave",
        }

    def _ddgs_text(self, query: str, max_results: int) -> dict[str, Any] | None:
        """Free DuckDuckGo text search via the ``ddgs`` package (no API key)."""
        try:
            from ddgs import DDGS
        except ImportError:
            try:
                from duckduckgo_search import DDGS  # type: ignore
            except ImportError:
                return None

        rows: list[dict[str, Any]] = []
        with DDGS() as client:
            rows = list(client.text(query, max_results=max_results))

        results: list[dict[str, str]] = []
        for item in rows:
            if not isinstance(item, dict):
                continue
            url = _normalize_url(str(item.get("href") or item.get("url") or ""))
            title = (item.get("title") or "").strip() or query
            snippet = (item.get("body") or item.get("snippet") or "").strip()[:600]
            if not url and not snippet:
                continue
            results.append({"title": title, "snippet": snippet, "url": url})

        return {
            "ok": True,
            "query": query,
            "results": results[:max_results],
            "source": "ddgs",
        }

    @staticmethod
    def _query_variants(query: str) -> list[str]:
        """Prefer shorter queries; Instant Answer / OpenSearch fail on long strings."""
        variants: list[str] = []
        q = re.sub(r"\s+", " ", query).strip()
        if q:
            variants.append(q)
        words = [w for w in re.split(r"\W+", q) if w]
        if len(words) > 4:
            variants.append(" ".join(words[:4]))
        if len(words) > 2:
            variants.append(" ".join(words[:2]))
        seen: set[str] = set()
        out: list[str] = []
        for item in variants:
            key = item.lower()
            if key not in seen:
                seen.add(key)
                out.append(item)
        return out

    def _duckduckgo(self, query: str, max_results: int) -> dict[str, Any]:
        url = "https://api.duckduckgo.com/?" + urlencode(
            {"q": query, "format": "json", "no_html": 1, "skip_disambig": 1}
        )
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        results: list[dict[str, str]] = []
        abstract = (data.get("AbstractText") or "").strip()
        if abstract:
            results.append(
                {
                    "title": data.get("Heading") or query,
                    "snippet": abstract,
                    "url": data.get("AbstractURL") or "",
                }
            )
        for item in data.get("RelatedTopics") or []:
            if len(results) >= max_results:
                break
            if not isinstance(item, dict) or "Topics" in item:
                continue
            text = (item.get("Text") or "").strip()
            link = (item.get("FirstURL") or "").strip()
            if text:
                results.append({"title": text[:100], "snippet": text, "url": link})
        return {
            "ok": True,
            "query": query,
            "results": results[:max_results],
            "source": "duckduckgo",
        }

    def _wikipedia_search(self, query: str, max_results: int) -> dict[str, Any]:
        """Use MediaWiki list=search + extracts (more reliable than opensearch)."""
        search_url = "https://en.wikipedia.org/w/api.php?" + urlencode(
            {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": max_results,
                "srprop": "snippet",
                "format": "json",
            }
        )
        search = self._get_json(search_url)
        hits = (search.get("query") or {}).get("search") or []
        if not hits:
            return {
                "ok": True,
                "query": query,
                "results": [],
                "source": "wikipedia-search",
            }

        titles = [h["title"] for h in hits[:max_results]]
        extract_url = "https://en.wikipedia.org/w/api.php?" + urlencode(
            {
                "action": "query",
                "prop": "extracts|info",
                "exintro": 1,
                "explaintext": 1,
                "exlimit": max_results,
                "inprop": "url",
                "titles": "|".join(titles),
                "format": "json",
            }
        )
        extracts = self._get_json(extract_url)
        pages = (extracts.get("query") or {}).get("pages") or {}
        by_title = {
            p.get("title"): p for p in pages.values() if isinstance(p, dict)
        }

        results: list[dict[str, str]] = []
        for hit in hits[:max_results]:
            title = hit["title"]
            page = by_title.get(title) or {}
            snippet = (page.get("extract") or "").strip()
            if not snippet:
                snippet = re.sub(r"<[^>]+>", "", hit.get("snippet") or "").strip()
            url = page.get("fullurl") or (
                "https://en.wikipedia.org/wiki/" + title.replace(" ", "_")
            )
            results.append(
                {
                    "title": title,
                    "snippet": snippet[:600] or title,
                    "url": url,
                }
            )
        return {
            "ok": True,
            "query": query,
            "results": results,
            "source": "wikipedia-search",
        }

    @staticmethod
    def _get_json(url: str) -> dict[str, Any]:
        req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        with urlopen(req, timeout=20) as resp:  # noqa: S310 — public API
            return json.loads(resp.read().decode("utf-8"))
