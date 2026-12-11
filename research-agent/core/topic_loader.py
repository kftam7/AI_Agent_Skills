"""Load topic YAML configs into a typed TopicConfig dataclass."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

TOPICS_DIR = Path(__file__).resolve().parent.parent / "topics"


@dataclass
class TopicConfig:
    """Typed representation of a research topic YAML file."""

    topic_id: str
    name: str
    description: str
    entities: list[str] = field(default_factory=list)
    data_sources: list[str] = field(default_factory=list)
    focus_areas: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    output_template: str = "research_note_v1"
    system_prompt_additions: str = ""


def _parse_topic(raw: dict[str, Any], source: Path) -> TopicConfig:
    required = ("topic_id", "name", "description")
    missing = [k for k in required if not raw.get(k)]
    if missing:
        raise ValueError(f"Topic file {source} missing required fields: {missing}")
    return TopicConfig(
        topic_id=str(raw["topic_id"]),
        name=str(raw["name"]),
        description=str(raw["description"]),
        entities=list(raw.get("entities") or []),
        data_sources=list(raw.get("data_sources") or []),
        focus_areas=list(raw.get("focus_areas") or []),
        tools=list(raw.get("tools") or []),
        output_template=str(raw.get("output_template") or "research_note_v1"),
        system_prompt_additions=str(raw.get("system_prompt_additions") or "").strip(),
    )


def _resolve_topic_path(topic_id: str) -> Path:
    """Resolve topics/{topic_id}.yaml, or a YAML whose topic_id field matches."""
    direct = TOPICS_DIR / f"{topic_id}.yaml"
    if direct.exists():
        return direct

    # Support short filenames from the spec (e.g. uranium.yaml with topic_id uranium_ai_power)
    if not TOPICS_DIR.exists():
        raise FileNotFoundError(f"Topics directory not found: {TOPICS_DIR}")

    for candidate in sorted(TOPICS_DIR.glob("*.yaml")):
        try:
            raw = yaml.safe_load(candidate.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        if not isinstance(raw, dict):
            continue
        if str(raw.get("topic_id", "")) == topic_id or candidate.stem == topic_id:
            return candidate

    available = sorted(p.stem for p in TOPICS_DIR.glob("*.yaml"))
    raise FileNotFoundError(
        f"Topic '{topic_id}' not found under {TOPICS_DIR}. "
        f"Available topic files: {available or '(none)'}"
    )


def load_topic(topic_id: str) -> TopicConfig:
    """
    Load a topic config by id.

    Looks for ``topics/{topic_id}.yaml`` first, then scans YAML files for a
    matching ``topic_id`` field (so ``uranium.yaml`` works with
    ``--topic uranium_ai_power``).
    """
    topic_id = (topic_id or "").strip()
    if not topic_id:
        raise ValueError("topic_id must be a non-empty string")

    path = _resolve_topic_path(topic_id)
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"Topic file {path} must contain a YAML mapping")
    return _parse_topic(raw, path)
