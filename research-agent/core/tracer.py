"""Structured JSON-lines tracing for research runs."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class Tracer:
    """Append-only JSONL tracer written under ``outputs/``."""

    def __init__(self, outputs_dir: Path | None = None) -> None:
        base = outputs_dir or (Path(__file__).resolve().parent.parent / "outputs")
        base.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.path = base / f"trace_{stamp}.jsonl"
        self._topic_id: str | None = None

    def set_topic(self, topic_id: str) -> None:
        """Bind subsequent events to a topic id."""
        self._topic_id = topic_id

    def log(self, event: str, **payload: Any) -> None:
        """Write one JSON line with event name, timestamp, and payload."""
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "topic_id": self._topic_id,
            **payload,
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")
