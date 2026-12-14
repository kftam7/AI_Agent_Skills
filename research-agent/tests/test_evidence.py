"""Unit tests for evidence board, memory, and compare helpers."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.compare import build_compare_report
from core.evidence import (
    classify_url,
    extract_claim_candidates,
    format_evidence_appendix,
    harvest_sources_from_tool_payload,
    score_claim,
)
from core.memory import ResearchMemory, query_fingerprint
from core.run_pack import write_run_pack


class EvidenceTests(unittest.TestCase):
    def test_classify_url_tiers(self) -> None:
        self.assertEqual(classify_url("https://www.cameco.com/invest"), "primary")
        self.assertEqual(classify_url("https://en.wikipedia.org/wiki/Uranium"), "encyclopedia")
        self.assertEqual(classify_url("https://www.reuters.com/article/x"), "secondary")

    def test_harvest_and_score_supported_claim(self) -> None:
        payload = json.dumps(
            {
                "ok": True,
                "results": [
                    {
                        "title": "Cameco cuts McArthur River production guidance",
                        "snippet": (
                            "Cameco cut 2025 production at McArthur River/Key Lake "
                            "to 14-15 million pounds U3O8 from 18 million pounds."
                        ),
                        "url": "https://www.cameco.com/invest/news",
                    }
                ],
            }
        )
        sources = harvest_sources_from_tool_payload(payload)
        self.assertEqual(sources[0].tier, "primary")
        claim = score_claim(
            "Cameco cut 2025 McArthur River/Key Lake guidance to roughly 14-15 million pounds",
            sources,
        )
        self.assertEqual(claim.status, "supported")
        self.assertTrue(claim.related_urls)

    def test_cited_url_marks_supported(self) -> None:
        claim = score_claim(
            "Cameco cut guidance (https://www.cameco.com/invest/q4).",
            [],
        )
        self.assertEqual(claim.status, "supported")
        self.assertIn("cameco.com", claim.related_urls[0])

    def test_unverified_numbers_without_overlap(self) -> None:
        sources = harvest_sources_from_tool_payload(
            json.dumps(
                {
                    "ok": True,
                    "results": [
                        {
                            "title": "Oklo overview",
                            "snippet": "Oklo develops advanced fission power plants.",
                            "url": "https://oklo.com/about",
                        }
                    ],
                }
            )
        )
        claim = score_claim(
            "Global uranium mine output will rise exactly 37.2% next quarter",
            sources,
        )
        self.assertEqual(claim.status, "unverified")

    def test_extract_bullets_skips_section_labels(self) -> None:
        md = (
            "- **Mine supply is being deliberately constrained.**\n"
            "- Cameco cut 2025 McArthur River guidance to 14-15 million pounds "
            "(https://investingnews.com/x)\n"
            "- Second quantitative finding with 25 ktU output\n"
        )
        claims = extract_claim_candidates(md)
        self.assertTrue(all("deliberately constrained" not in c.lower() for c in claims))
        self.assertGreaterEqual(len(claims), 1)

    def test_memory_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mem = ResearchMemory(root)
            run_dir = write_run_pack(
                root,
                topic_id="uranium_ai_power",
                topic_name="Uranium for AI Power",
                query="supply outlook",
                provider="deepseek",
                markdown="# note\n",
                sources=[{"url": "https://cameco.com", "tier": "primary"}],
                claims=[{"text": "x", "status": "supported"}],
                trace_path=None,
                summary_preview="Tight supply",
            )
            meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
            mem.record(meta, run_dir)
            hits = mem.history(topic_id="uranium_ai_power")
            self.assertEqual(len(hits), 1)
            self.assertEqual(
                hits[0].fingerprint,
                query_fingerprint("uranium_ai_power", "supply outlook"),
            )
            block = mem.memory_context_block("uranium_ai_power", "supply outlook")
            self.assertIn("Prior research memory", block)

    def test_compare_report_scoreboard(self) -> None:
        report = build_compare_report(
            query="q",
            topic_name="Uranium",
            results=[
                {
                    "provider": "deepseek",
                    "markdown": "## Summary\nAlpha summary\n",
                    "claims": [{"text": "shared claim about cameco", "status": "supported"}],
                    "sources": [],
                    "run_dir": "outputs/runs/a",
                    "claim_counts": {"supported": 1, "unverified": 0},
                    "source_tier_counts": {"primary": 2},
                },
                {
                    "provider": "minimax",
                    "markdown": "## Summary\nBeta summary\n",
                    "claims": [
                        {"text": "shared claim about cameco", "status": "supported"},
                        {"text": "only minimax claim", "status": "supported"},
                    ],
                    "sources": [],
                    "run_dir": "outputs/runs/b",
                    "claim_counts": {"supported": 2, "unverified": 1},
                    "source_tier_counts": {"primary": 1},
                },
            ],
        )
        self.assertIn("Scoreboard", report)
        self.assertIn("deepseek", report)
        self.assertIn("Shared supported claims", report)

    def test_evidence_appendix_renders(self) -> None:
        sources = harvest_sources_from_tool_payload(
            json.dumps(
                {
                    "ok": True,
                    "results": [
                        {
                            "title": "WNA",
                            "snippet": "Kazakhstan uranium",
                            "url": "https://world-nuclear.org/kazakhstan",
                        }
                    ],
                }
            )
        )
        claims = [score_claim("Kazakhstan is a major uranium producer", sources)]
        md = format_evidence_appendix(sources, claims)
        self.assertIn("Evidence Board", md)
        self.assertIn("Claim ledger", md)


if __name__ == "__main__":
    unittest.main()
