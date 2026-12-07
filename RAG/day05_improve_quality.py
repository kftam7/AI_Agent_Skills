#!/usr/bin/env python3
"""
Day 5 — Quality knobs: chunk overlap, top-k, score floor, grounded prompting.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from lib.chunking import chunk_documents, load_documents
from lib.generate import answer_with_context
from lib.store import VectorStore

HERE = Path(__file__).resolve().parent
DOCS = HERE / "data" / "docs"

DEFAULT_Q = "Is the Aurora Bottle dishwasher-safe according to our docs?"


def build(strategy: str, **kwargs) -> VectorStore:
    docs = load_documents(DOCS)
    chunks = chunk_documents(docs, strategy=strategy, **kwargs)
    store = VectorStore()
    store.add_chunks(chunks)
    return store


def retrieve_filtered(store: VectorStore, question: str, top_k: int, min_score: float):
    hits = store.search(question, top_k=top_k)
    kept = [(s, it) for s, it in hits if s >= min_score]
    return kept


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?", default=DEFAULT_Q)
    parser.add_argument("--provider", default=None)
    args = parser.parse_args()

    experiments = [
        {"name": "fixed-small", "strategy": "fixed", "kwargs": {"size": 180, "overlap": 40}, "top_k": 5, "min_score": 0.0},
        {"name": "fixed-large", "strategy": "fixed", "kwargs": {"size": 700, "overlap": 100}, "top_k": 3, "min_score": 0.0},
        {"name": "markdown+filter", "strategy": "markdown", "kwargs": {}, "top_k": 4, "min_score": 0.15},
    ]

    for exp in experiments:
        store = build(exp["strategy"], **exp["kwargs"])
        kept = retrieve_filtered(store, args.question, exp["top_k"], exp["min_score"])
        print("=" * 72)
        print(f"experiment={exp['name']}  kept={len(kept)}/{exp['top_k']}  min_score={exp['min_score']}")
        for score, item in kept:
            print(f"  {score:.3f} {item.chunk.chunk_id}")
        contexts = [
            {"source": it.chunk.source, "doc_id": it.chunk.doc_id, "text": it.chunk.text, "score": sc}
            for sc, it in kept
        ]
        if not contexts:
            print("  (no chunks passed filter — model should say it doesn't know)")
        answer = answer_with_context(args.question, contexts, provider=args.provider)
        print("\nAnswer:\n", answer, "\n")

    print(
        "Capture in notes: which setting best avoided inventing dishwasher safety?"
    )


if __name__ == "__main__":
    main()
