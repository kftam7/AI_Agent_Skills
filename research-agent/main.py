#!/usr/bin/env python3
"""
Entry point for the modular research agent.

Examples:
  python main.py --topic uranium_ai_power \\
    --query "What is the current uranium supply outlook for AI data centers?" \\
    --provider deepseek

  python main.py --topic uranium_ai_power --query "..." --compare deepseek,minimax

  python main.py --history --topic uranium_ai_power
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.compare import build_compare_report  # noqa: E402
from core.memory import ResearchMemory  # noqa: E402
from core.orchestrator import ResearchAgent  # noqa: E402

OUTPUTS = ROOT / "outputs"
PROVIDERS = ("grok", "deepseek", "minimax")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Modular research agent — topic YAML + tools + evidence packs "
            "(not just a chat wrapper)."
        )
    )
    parser.add_argument(
        "--topic",
        help="Topic id (e.g. uranium_ai_power, cooling, grid_equipment)",
    )
    parser.add_argument("--query", help="Research question")
    parser.add_argument(
        "--provider",
        default="grok",
        choices=list(PROVIDERS),
        help="LLM provider (default: grok)",
    )
    parser.add_argument(
        "--compare",
        metavar="P1,P2",
        help="Run the same query on multiple providers (comma-separated)",
    )
    parser.add_argument(
        "--use-memory",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Inject prior local research into the prompt (default: true)",
    )
    parser.add_argument(
        "--history",
        action="store_true",
        help="List prior research packs (optionally filter with --topic)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=15,
        help="History limit (default: 15)",
    )
    return parser


def _print_history(topic: str | None, limit: int) -> int:
    mem = ResearchMemory(OUTPUTS)
    rows = mem.history(topic_id=topic, limit=limit)
    if not rows:
        print("No saved research packs yet. Run a query first.")
        return 0
    for hit in rows:
        print(
            f"{hit.created_at}  {hit.topic_id:20}  {hit.provider:8}  "
            f"{hit.run_id}"
        )
        print(f"  Q: {hit.query}")
        if hit.summary_preview:
            print(f"  → {hit.summary_preview[:160]}")
        print(f"  pack: {hit.run_dir}")
        print()
    return 0


def _run_single(args: argparse.Namespace) -> int:
    if not args.topic or not args.query:
        print("ERROR: --topic and --query are required", file=sys.stderr)
        return 2
    agent = ResearchAgent(
        topic_id=args.topic,
        llm_provider=args.provider,
        use_memory=args.use_memory,
    )
    result = agent.research(args.query)
    print(result.markdown)
    print(
        f"\n(Research pack: {result.run_dir}"
        f" — note.md, claims.json, sources.json, trace.jsonl)",
        file=sys.stderr,
    )
    return 0


def _run_compare(args: argparse.Namespace) -> int:
    if not args.topic or not args.query:
        print("ERROR: --topic and --query are required for --compare", file=sys.stderr)
        return 2
    providers = [p.strip().lower() for p in args.compare.split(",") if p.strip()]
    if len(providers) < 2:
        print("ERROR: --compare needs at least two providers", file=sys.stderr)
        return 2
    for p in providers:
        if p not in PROVIDERS:
            print(
                f"ERROR: unknown provider {p!r}. Choose: {', '.join(PROVIDERS)}",
                file=sys.stderr,
            )
            return 2

    results = []
    for provider in providers:
        print(f"Running provider={provider} …", file=sys.stderr)
        agent = ResearchAgent(
            topic_id=args.topic,
            llm_provider=provider,
            use_memory=args.use_memory,
        )
        result = agent.research(args.query)
        results.append(
            {
                "provider": provider,
                "markdown": result.markdown,
                "claims": result.claims,
                "sources": result.sources,
                "run_dir": str(result.run_dir),
                "claim_counts": result.claim_counts,
                "source_tier_counts": result.source_tier_counts,
            }
        )

    from datetime import datetime, timezone

    from core.topic_loader import load_topic

    topic = load_topic(args.topic)
    report = build_compare_report(
        query=args.query,
        topic_name=topic.name,
        results=results,
    )
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = OUTPUTS / "runs" / f"compare_{topic.topic_id}_{stamp}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"\n(Compare report saved: {out})", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.history:
            return _print_history(args.topic, args.limit)
        if args.compare:
            return _run_compare(args)
        return _run_single(args)
    except FileNotFoundError as exc:
        print(f"Topic error: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"Config/API error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
