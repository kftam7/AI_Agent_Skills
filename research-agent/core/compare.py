"""Provider comparison — a chat UI cannot A/B your own tool loop this way."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass
class CompareResult:
    markdown: str
    providers: list[str]
    run_dirs: list[str]


def _summary_of(note: str) -> str:
    lines = []
    capture = False
    for line in (note or "").splitlines():
        lower = line.strip().lower()
        if lower.startswith("## summary"):
            capture = True
            continue
        if capture and lower.startswith("## "):
            break
        if capture:
            lines.append(line)
    text = "\n".join(lines).strip()
    return text or (note or "")[:500]


def _normalize_claim_key(text: str) -> str:
    """
    Soft key for agreement: strip URLs/punctuation and keep a short stem.

    Exact full-text match was too brittle across providers that paraphrase.
    """
    text = re.sub(r"https?://\S+", " ", text or "")
    text = re.sub(r"\[[^\]]*\]", " ", text)
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    # Keep first ~12 content words so paraphrases can still collide
    words = [w for w in text.split() if len(w) > 2][:12]
    return " ".join(words)


def _supported_claims(claims: list[dict[str, Any]]) -> set[str]:
    out: set[str] = set()
    for c in claims:
        if c.get("status") == "supported":
            key = _normalize_claim_key(str(c.get("text") or ""))
            if key:
                out.add(key)
    return out


def build_compare_report(
    *,
    query: str,
    topic_name: str,
    results: list[dict[str, Any]],
) -> str:
    """
    Build a side-by-side Markdown report from multiple ResearchResult-like dicts.

    Each item: provider, markdown, claims, sources, run_dir, claim_counts, source_tier_counts
    """
    lines = [
        f"# Provider Compare: {topic_name}",
        "",
        f"**Query**: {query}",
        "",
        "## Why this matters",
        "",
        "A single ChatGPT/Grok answer is one opaque sample. This report runs the "
        "**same topic config + same tools** across providers and surfaces where "
        "they agree, where evidence is thin, and which pack to hand a stakeholder.",
        "",
        "## Scoreboard",
        "",
        "| Provider | Supported claims | Unverified claims | Primary sources | Pack |",
        "|---|---:|---:|---:|---|",
    ]
    for item in results:
        counts = item.get("claim_counts") or {}
        tiers = item.get("source_tier_counts") or {}
        lines.append(
            f"| {item['provider']} | {counts.get('supported', 0)} | "
            f"{counts.get('unverified', 0)} | {tiers.get('primary', 0)} | "
            f"`{item.get('run_dir', '')}` |"
        )

    lines.extend(["", "## Summary snapshots", ""])
    for item in results:
        lines.append(f"### {item['provider']}")
        lines.append("")
        lines.append(_summary_of(str(item.get("markdown") or "")))
        lines.append("")

    # Agreement on supported claims (rough string overlap)
    if len(results) >= 2:
        sets = [_supported_claims(list(item.get("claims") or [])) for item in results]
        shared = set.intersection(*sets) if sets and all(sets) else set()
        only: dict[str, list[str]] = {}
        for item, s in zip(results, sets):
            only[item["provider"]] = sorted(s - shared)[:8]
        lines.extend(
            [
                "## Agreement (supported claims only)",
                "",
                f"- Shared supported claims: **{len(shared)}**",
            ]
        )
        for text in sorted(shared)[:10]:
            lines.append(f"  - {text}")
        lines.append("")
        for provider, vals in only.items():
            lines.append(f"- Only in **{provider}** (supported): {len(vals)}")
            for text in vals[:5]:
                lines.append(f"  - {text}")
        lines.append("")

    lines.extend(
        [
            "## How to use this",
            "",
            "1. Open each run pack under `outputs/runs/`.",
            "2. Prefer claims marked **supported** with primary/secondary tiers.",
            "3. Treat unverified quantitative claims as TODOs, not facts.",
            "",
        ]
    )
    return "\n".join(lines)
