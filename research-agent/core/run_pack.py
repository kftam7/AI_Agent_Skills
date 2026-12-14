"""Write a stakeholder-ready research pack for each run."""

from __future__ import annotations

import json
import shutil
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class RunMeta:
    run_id: str
    topic_id: str
    topic_name: str
    query: str
    provider: str
    created_at: str
    note_file: str = "note.md"
    sources_file: str = "sources.json"
    claims_file: str = "claims.json"
    trace_file: str = "trace.jsonl"
    summary_preview: str = ""
    claim_counts: dict[str, int] = field(default_factory=dict)
    source_tier_counts: dict[str, int] = field(default_factory=dict)


def new_run_id(topic_id: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{topic_id}_{stamp}"


def write_run_pack(
    outputs_dir: Path,
    *,
    topic_id: str,
    topic_name: str,
    query: str,
    provider: str,
    markdown: str,
    sources: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    trace_path: Path | None,
    summary_preview: str = "",
) -> Path:
    """
    Create ``outputs/runs/<run_id>/`` with note + evidence artifacts.

    This pack is the buy-in artifact: something you can email or attach to a
    review that a chat transcript is not.
    """
    run_id = new_run_id(topic_id)
    run_dir = outputs_dir / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    (run_dir / "note.md").write_text(markdown, encoding="utf-8")
    (run_dir / "sources.json").write_text(
        json.dumps(sources, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (run_dir / "claims.json").write_text(
        json.dumps(claims, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    if trace_path and trace_path.exists():
        shutil.copy2(trace_path, run_dir / "trace.jsonl")

    claim_counts: dict[str, int] = {}
    for c in claims:
        status = str(c.get("status") or "unknown")
        claim_counts[status] = claim_counts.get(status, 0) + 1
    tier_counts: dict[str, int] = {}
    for s in sources:
        tier = str(s.get("tier") or "unknown")
        tier_counts[tier] = tier_counts.get(tier, 0) + 1

    meta = RunMeta(
        run_id=run_id,
        topic_id=topic_id,
        topic_name=topic_name,
        query=query,
        provider=provider,
        created_at=datetime.now(timezone.utc).isoformat(),
        summary_preview=(summary_preview or "")[:500],
        claim_counts=claim_counts,
        source_tier_counts=tier_counts,
    )
    (run_dir / "meta.json").write_text(
        json.dumps(asdict(meta), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Flat convenience copy of the note (keeps prior CLI expectation)
    flat = outputs_dir / f"{run_id}.md"
    flat.write_text(markdown, encoding="utf-8")
    return run_dir
