#!/usr/bin/env python3
"""
Day 2 — Chunking strategies + retrieval (no LLM generation yet).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from lib.chunking import chunk_documents, load_documents
from lib.store import VectorStore

DOCS = Path(__file__).resolve().parent / "data" / "docs"

QUESTIONS = [
    "What problems does RAG solve?",
    "Does the model execute tools itself?",
    "Is the Aurora Bottle dishwasher-safe?",
    "Which providers have embeddings in this course?",
]


def demo_strategy(name: str, docs: list[dict], **kwargs) -> VectorStore:
    chunks = chunk_documents(docs, strategy=name, **kwargs)
    store = VectorStore()
    store.add_chunks(chunks)
    print(f"\n=== strategy={name}  chunks={len(chunks)} ===")
    lengths = [len(c.text) for c in chunks]
    if lengths:
        print(
            f"chunk chars: min={min(lengths)} avg={sum(lengths)//len(lengths)} max={max(lengths)}"
        )
    for q in QUESTIONS:
        hits = store.search(q, top_k=2)
        print(f"\nQ: {q}")
        for score, item in hits:
            preview = item.chunk.text.replace("\n", " ")[:120]
            print(f"  {score:.3f}  {item.chunk.chunk_id}  {preview}…")
    return store


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--strategy",
        choices=["fixed", "paragraph", "markdown", "all"],
        default="all",
    )
    args = parser.parse_args()
    docs = load_documents(DOCS)
    print(f"Loaded {len(docs)} docs from {DOCS}")

    if args.strategy == "all":
        demo_strategy("fixed", docs, size=350, overlap=60)
        demo_strategy("paragraph", docs, max_chars=500)
        demo_strategy("markdown", docs)
        print(
            "\nNotes to capture: which strategy retrieved dishwasher / MCP facts more cleanly?"
        )
    else:
        demo_strategy(args.strategy, docs)


if __name__ == "__main__":
    main()
