#!/usr/bin/env python3
"""
Day 3 — Minimal end-to-end RAG (no framework).

1) load docs  2) chunk  3) embed  4) store (memory + optional JSON)
5) retrieve  6) generate with / without context for comparison
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lib.chunking import chunk_documents, load_documents
from lib.generate import answer_with_context, answer_without_context
from lib.store import VectorStore

HERE = Path(__file__).resolve().parent
DOCS = HERE / "data" / "docs"
CACHE = HERE / "lab_output" / "index.json"


def build_index(strategy: str = "markdown") -> VectorStore:
    docs = load_documents(DOCS)
    chunks = chunk_documents(docs, strategy=strategy)
    store = VectorStore()
    store.add_chunks(chunks)
    store.save(CACHE)
    print(f"Indexed {len(chunks)} chunks → {CACHE}")
    return store


def run_once(store: VectorStore, question: str, *, top_k: int, provider: str | None) -> dict:
    hits = store.search(question, top_k=top_k)
    contexts = [
        {
            "doc_id": item.chunk.doc_id,
            "source": item.chunk.source,
            "text": item.chunk.text,
            "score": score,
        }
        for score, item in hits
    ]
    print("\n" + "=" * 72)
    print(f"Q: {question}")
    print("- retrieved -")
    for c in contexts:
        print(f"  {c['score']:.3f}  {c['doc_id']}  {c['text'][:90].replace(chr(10),' ')}…")

    grounded = answer_with_context(question, contexts, provider=provider)
    bare = answer_without_context(question, provider=provider)

    print("\n[RAG-grounded]")
    print(grounded)
    print("\n[Pure LLM — no docs]")
    print(bare)

    return {
        "question": question,
        "contexts": contexts,
        "rag_answer": grounded,
        "bare_answer": bare,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 3 minimal RAG pipeline")
    parser.add_argument("question", nargs="?", default="What problems does RAG solve?")
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--provider", default=None, help="deepseek|minimax|grok")
    parser.add_argument("--strategy", default="markdown")
    parser.add_argument(
        "--compare-file",
        type=Path,
        default=HERE / "lab_output" / "day03_compare.json",
    )
    args = parser.parse_args()

    if args.rebuild or not CACHE.exists():
        store = build_index(args.strategy)
    else:
        store = VectorStore.load(CACHE)
        print(f"Loaded index ({len(store.items)} chunks) from {CACHE}")

    result = run_once(store, args.question, top_k=args.top_k, provider=args.provider)
    args.compare_file.parent.mkdir(parents=True, exist_ok=True)
    args.compare_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"\nSaved comparison → {args.compare_file}")


if __name__ == "__main__":
    main()
