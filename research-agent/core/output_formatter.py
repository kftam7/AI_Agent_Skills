"""Format final LLM text into a Markdown research note."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from .topic_loader import TopicConfig

_URL_RE = re.compile(r"https?://[^\s\)\]\>\"']+")


def _extract_urls(text: str) -> list[str]:
    seen: set[str] = set()
    urls: list[str] = []
    for match in _URL_RE.findall(text or ""):
        url = match.rstrip(".,;")
        if url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def _split_sections(body: str) -> dict[str, str]:
    """Best-effort parse of model markdown into summary / findings / risks."""
    sections = {"summary": "", "findings": "", "risks": ""}
    current = "summary"
    buckets: dict[str, list[str]] = {"summary": [], "findings": [], "risks": []}
    for line in (body or "").splitlines():
        lower = line.strip().lower()
        if lower.startswith("## summary"):
            current = "summary"
            continue
        if lower.startswith("## key findings") or lower.startswith("## findings"):
            current = "findings"
            continue
        if lower.startswith("## risks") or "constraint" in lower and lower.startswith("##"):
            current = "risks"
            continue
        if lower.startswith("## sources"):
            current = "summary"  # ignore model sources block; we rebuild
            continue
        if lower.startswith("# ") and "research note" in lower:
            continue
        buckets[current].append(line)
    for key, lines in buckets.items():
        sections[key] = "\n".join(lines).strip()
    return sections


def format_research_note(
    topic: TopicConfig,
    query: str,
    final_text: str,
) -> str:
    """
    Produce a clean Markdown research note.

    Uses the model body when already well structured; otherwise wraps it into
    the required template sections.
    """
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sections = _split_sections(final_text)
    summary = sections["summary"] or final_text.strip()
    findings = sections["findings"]
    risks = sections["risks"]

    if not findings:
        # Turn non-empty paragraphs/bullets into findings when model omitted headers
        bullets = [
            ln.strip()
            for ln in final_text.splitlines()
            if ln.strip().startswith(("-", "*", "•"))
        ]
        findings = "\n".join(bullets) if bullets else "- See summary above."

    if not risks:
        risks = "- Not explicitly identified in the model response; verify with primary sources."

    urls = _extract_urls(final_text)
    if urls:
        sources_md = "\n".join(f"- [{u}]({u})" for u in urls)
    else:
        sources_md = (
            "- No explicit URLs returned by tools; re-run with web_search "
            "or verify claims manually."
        )

    return (
        f"# Research Note: {topic.name}\n\n"
        f"**Query**: {query}\n\n"
        f"**Date**: {date}\n\n"
        f"## Summary\n{summary}\n\n"
        f"## Key Findings\n{findings}\n\n"
        f"## Risks & Constraints\n{risks}\n\n"
        f"## Sources\n{sources_md}\n"
    )


def save_research_note(markdown: str, outputs_dir: Path, topic_id: str) -> Path:
    """Write the note under outputs/ and return the path."""
    outputs_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = outputs_dir / f"{topic_id}_{stamp}.md"
    path.write_text(markdown, encoding="utf-8")
    return path
