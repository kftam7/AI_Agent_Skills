"""Simple web search tool returning summarized results with sources."""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import requests

from .base import BaseTool

UA = "research-agent/1.0 (educational)"


class WebSearchTool(BaseTool):
    """Best-effort public web/data lookup with source URLs."""

    name = "web_search"
    description = (
        "Search the public web for recent or factual information. "
        "Returns a short summary list with source titles and URLs."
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

        # Prefer DuckDuckGo Instant Answer; fall back to Wikipedia OpenSearch.
        try:
            payload = self._duckduckgo(query, max_results)
            if payload.get("results"):
                return json.dumps(payload)
        except Exception as exc:  # noqa: BLE001
            ddg_error = str(exc)
        else:
            ddg_error = "no DuckDuckGo hits"

        try:
            payload = self._wikipedia(query, max_results)
            payload["note"] = f"fallback after DuckDuckGo: {ddg_error}"
            return json.dumps(payload)
        except Exception as exc:  # noqa: BLE001
            return json.dumps(
                {
                    "ok": False,
                    "query": query,
                    "error": f"web_search failed: {exc}",
                    "prior_error": ddg_error,
                }
            )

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
        return {"ok": True, "query": query, "results": results[:max_results], "source": "duckduckgo"}

    def _wikipedia(self, query: str, max_results: int) -> dict[str, Any]:
        url = "https://en.wikipedia.org/w/api.php?" + urlencode(
            {
                "action": "opensearch",
                "search": query,
                "limit": max_results,
                "namespace": 0,
                "format": "json",
            }
        )
        req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        with urlopen(req, timeout=20) as resp:  # noqa: S310 — public API
            data = json.loads(resp.read().decode("utf-8"))
        titles, descs, urls = data[1], data[2], data[3]
        results = [
            {"title": t, "snippet": d or t, "url": u}
            for t, d, u in zip(titles, descs, urls)
        ]
        return {
            "ok": True,
            "query": query,
            "results": results,
            "source": "wikipedia-opensearch",
        }
