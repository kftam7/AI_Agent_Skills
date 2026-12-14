"""Verify topic switching changes config/tools without core hardcoding."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.llm_client import PROVIDERS, minimax_base_url
from core.orchestrator import _looks_like_raw_tool_payload  # noqa: PLC2701
from core.topic_loader import load_topic
from tools.registry import get_tools_for_topic, list_registered_tools
from tools.web_search import WebSearchTool


class TopicSwitchTests(unittest.TestCase):
    def test_load_uranium_by_topic_id(self) -> None:
        topic = load_topic("uranium_ai_power")
        self.assertEqual(topic.topic_id, "uranium_ai_power")
        self.assertIn("web_search", topic.tools)
        self.assertTrue(topic.system_prompt_additions)

    def test_load_by_filename_stem(self) -> None:
        topic = load_topic("cooling")
        self.assertEqual(topic.topic_id, "cooling")
        self.assertEqual(topic.name, "AI Data Center Cooling")

    def test_topics_differ(self) -> None:
        a = load_topic("uranium_ai_power")
        b = load_topic("grid_equipment")
        self.assertNotEqual(a.name, b.name)
        self.assertNotEqual(a.focus_areas, b.focus_areas)
        self.assertNotEqual(a.entities, b.entities)

    def test_tools_come_from_topic_yaml(self) -> None:
        topic = load_topic("uranium_ai_power")
        tools = get_tools_for_topic(topic)
        self.assertEqual([t.name for t in tools], topic.tools)
        self.assertIn("web_search", list_registered_tools())

    def test_missing_topic_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            load_topic("does_not_exist_topic")

    def test_minimax_provider_registered(self) -> None:
        self.assertIn("minimax", PROVIDERS)
        self.assertEqual(PROVIDERS["minimax"]["api_key_env"], "MINIMAX_API_KEY")

    def test_minimax_region_cn(self) -> None:
        import os

        old_region = os.environ.get("MINIMAX_REGION")
        old_base = os.environ.get("MINIMAX_BASE_URL")
        try:
            os.environ.pop("MINIMAX_BASE_URL", None)
            os.environ["MINIMAX_REGION"] = "cn"
            self.assertEqual(minimax_base_url(), "https://api.minimaxi.com/v1")
            os.environ["MINIMAX_REGION"] = "global"
            self.assertEqual(minimax_base_url(), "https://api.minimax.io/v1")
        finally:
            if old_region is None:
                os.environ.pop("MINIMAX_REGION", None)
            else:
                os.environ["MINIMAX_REGION"] = old_region
            if old_base is None:
                os.environ.pop("MINIMAX_BASE_URL", None)
            else:
                os.environ["MINIMAX_BASE_URL"] = old_base

    def test_detects_raw_tool_json(self) -> None:
        self.assertTrue(
            _looks_like_raw_tool_payload(
                '{"ok": true, "query": "x", "results": [], "source": "duckduckgo"}'
            )
        )
        self.assertFalse(
            _looks_like_raw_tool_payload("## Summary\nSupply remains constrained.")
        )

    def test_web_search_returns_hits(self) -> None:
        import json

        raw = WebSearchTool().run(query="Cameco uranium", max_results=2)
        payload = json.loads(raw)
        self.assertTrue(payload.get("ok"))
        self.assertGreaterEqual(len(payload.get("results") or []), 1)
        self.assertIn("url", payload["results"][0])
        # Prefer free ddgs when available; Wikipedia remains a valid fallback.
        self.assertIn(payload.get("source"), {"ddgs", "wikipedia-search", "duckduckgo", "tavily", "brave"})

    def test_optional_search_backends_skip_without_keys(self) -> None:
        import os

        tool = WebSearchTool()
        old_tavily = os.environ.get("TAVILY_API_KEY")
        old_brave = os.environ.get("BRAVE_API_KEY")
        try:
            os.environ.pop("TAVILY_API_KEY", None)
            os.environ.pop("BRAVE_API_KEY", None)
            self.assertIsNone(tool._tavily("test", 3))
            self.assertIsNone(tool._brave("test", 3))
        finally:
            if old_tavily is None:
                os.environ.pop("TAVILY_API_KEY", None)
            else:
                os.environ["TAVILY_API_KEY"] = old_tavily
            if old_brave is None:
                os.environ.pop("BRAVE_API_KEY", None)
            else:
                os.environ["BRAVE_API_KEY"] = old_brave


if __name__ == "__main__":
    unittest.main()
