"""Persistent research memory across runs (local JSONL index)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def query_fingerprint(topic_id: str, query: str) -> str:
    raw = f"{topic_id}::{query.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


@dataclass
class MemoryHit:
    run_id: str
    topic_id: str
    query: str
    provider: str
    created_at: str
    run_dir: str
    summary_preview: str
    fingerprint: str


class ResearchMemory:
    """Append-only index of prior research packs under ``outputs/memory.jsonl``."""

    def __init__(self, outputs_dir: Path) -> None:
        self.outputs_dir = outputs_dir
        self.path = outputs_dir / "memory.jsonl"
        outputs_dir.mkdir(parents=True, exist_ok=True)

    def record(self, meta: dict[str, Any], run_dir: Path) -> None:
        row = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "fingerprint": query_fingerprint(meta["topic_id"], meta["query"]),
            "run_id": meta["run_id"],
            "topic_id": meta["topic_id"],
            "query": meta["query"],
            "provider": meta["provider"],
            "created_at": meta.get("created_at"),
            "run_dir": str(run_dir),
            "summary_preview": meta.get("summary_preview") or "",
            "claim_counts": meta.get("claim_counts") or {},
            "source_tier_counts": meta.get("source_tier_counts") or {},
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _load(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows

    def history(self, topic_id: str | None = None, limit: int = 20) -> list[MemoryHit]:
        rows = self._load()
        if topic_id:
            rows = [r for r in rows if r.get("topic_id") == topic_id]
        rows = list(reversed(rows))[: max(1, limit)]
        return [
            MemoryHit(
                run_id=str(r.get("run_id") or ""),
                topic_id=str(r.get("topic_id") or ""),
                query=str(r.get("query") or ""),
                provider=str(r.get("provider") or ""),
                created_at=str(r.get("created_at") or r.get("ts") or ""),
                run_dir=str(r.get("run_dir") or ""),
                summary_preview=str(r.get("summary_preview") or ""),
                fingerprint=str(r.get("fingerprint") or ""),
            )
            for r in rows
        ]

    def prior_for_query(
        self, topic_id: str, query: str, *, exclude_run_id: str | None = None
    ) -> MemoryHit | None:
        fp = query_fingerprint(topic_id, query)
        for row in reversed(self._load()):
            if row.get("fingerprint") != fp:
                continue
            if exclude_run_id and row.get("run_id") == exclude_run_id:
                continue
            return MemoryHit(
                run_id=str(row.get("run_id") or ""),
                topic_id=str(row.get("topic_id") or ""),
                query=str(row.get("query") or ""),
                provider=str(row.get("provider") or ""),
                created_at=str(row.get("created_at") or row.get("ts") or ""),
                run_dir=str(row.get("run_dir") or ""),
                summary_preview=str(row.get("summary_preview") or ""),
                fingerprint=str(row.get("fingerprint") or ""),
            )
        return None

    def memory_context_block(self, topic_id: str, query: str, limit: int = 3) -> str:
        """Text injected into the system prompt so the agent builds on prior work."""
        fp = query_fingerprint(topic_id, query)
        same = [r for r in reversed(self._load()) if r.get("fingerprint") == fp][:limit]
        topic_recent = [
            r
            for r in reversed(self._load())
            if r.get("topic_id") == topic_id and r.get("fingerprint") != fp
        ][:limit]
        if not same and not topic_recent:
            return ""

        lines = [
            "Prior research memory (from this workspace — use for continuity; "
            "re-verify numbers with tools before repeating them):"
        ]
        if same:
            lines.append("Earlier runs of this exact question:")
            for r in same:
                lines.append(
                    f"- {r.get('created_at')} via {r.get('provider')}: "
                    f"{(r.get('summary_preview') or '')[:240]}"
                )
        if topic_recent:
            lines.append("Other recent notes on this topic:")
            for r in topic_recent:
                lines.append(
                    f"- Q: {(r.get('query') or '')[:120]} → "
                    f"{(r.get('summary_preview') or '')[:180]}"
                )
        return "\n".join(lines)


def format_delta_section(prior: MemoryHit | None, current_summary: str) -> str:
    """Append a continuity section chatbots don't keep by default."""
    if prior is None:
        return (
            "## Continuity\n"
            "- No prior run of this exact question in local memory.\n"
        )
    return (
        "## Continuity\n"
        f"- Prior run: `{prior.run_id}` ({prior.provider}, {prior.created_at})\n"
        f"- Prior summary preview: {prior.summary_preview or '(empty)'}\n"
        f"- Current summary preview: {(current_summary or '')[:400]}\n"
        "- Review both packs under `outputs/runs/` to see what changed.\n"
    )
