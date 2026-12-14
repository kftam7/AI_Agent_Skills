#!/usr/bin/env python3
"""
Entry point for the modular research agent.

Example:
  python main.py --topic uranium_ai_power \\
    --query "What is the current uranium supply outlook for AI data centers?" \\
    --provider grok
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure package imports work when run as `python main.py`
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.orchestrator import ResearchAgent  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Modular research agent (topic YAML + tool calling)."
    )
    parser.add_argument(
        "--topic",
        required=True,
        help="Topic id (e.g. uranium_ai_power, cooling, grid_equipment)",
    )
    parser.add_argument("--query", required=True, help="Research question")
    parser.add_argument(
        "--provider",
        default="grok",
        choices=["grok", "deepseek", "minimax"],
        help="LLM provider (default: grok)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        agent = ResearchAgent(topic_id=args.topic, llm_provider=args.provider)
        note = agent.research(args.query)
    except FileNotFoundError as exc:
        print(f"Topic error: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"Config/API error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    print(note)
    print("\n(Notes and traces are saved under research-agent/outputs/)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
