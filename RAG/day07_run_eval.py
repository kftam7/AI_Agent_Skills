#!/usr/bin/env python3
"""
Day 7 — Run the test question set and save evidence JSON.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from day06_search_docs_tool import search_docs
from lib.generate import answer_with_context, answer_without_context

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "tests" / "questions.json"
OUT = HERE / "lab_output" / "eval_results.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default=None)
    parser.add_argument("--limit", type=int, default=0, help="0 = all questions")
    parser.add_argument("--skip-bare", action="store_true", help="Only RAG answers (fewer API calls)")
    args = parser.parse_args()

    cases = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    if args.limit:
        cases = cases[: args.limit]

    rows = []
    for case in cases:
        q = case["question"]
        print("=" * 72)
        print(q)
        retrieved = search_docs(q, top_k=case.get("top_k", 3))
        rag = answer_with_context(q, retrieved.get("results") or [], provider=args.provider)
        bare = None
        if not args.skip_bare:
            bare = answer_without_context(q, provider=args.provider)
        print("[RAG]", rag[:300], "…\n" if len(rag) > 300 else "\n")
        rows.append(
            {
                "id": case["id"],
                "question": q,
                "expect": case.get("expect"),
                "retrieved": retrieved,
                "rag_answer": rag,
                "bare_answer": bare,
            }
        )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "provider": args.provider,
        "results": rows,
    }
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
