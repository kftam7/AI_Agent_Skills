#!/usr/bin/env python3
"""
Day 6 — Expose retrieval as a tool your agent / MCP can call.

Provides:
  - search_docs(query, top_k) function
  - CLI demo
  - Optional: print an MCP-ready tool schema snippet

This links Week 4 RAG back to Week 2 tool loops and Week 3 MCP.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from lib.chunking import chunk_documents, load_documents
from lib.generate import answer_with_context
from lib.store import VectorStore

HERE = Path(__file__).resolve().parent
DOCS = HERE / "data" / "docs"
INDEX = HERE / "lab_output" / "index.json"

SEARCH_DOCS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "search_docs",
        "description": (
            "Search the AI Agent Skills / lab documents and return top matching chunks "
            "with sources. Use before answering questions about this project."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k": {"type": "integer", "description": "1-8, default 4"},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
}


def ensure_store() -> VectorStore:
    if INDEX.exists():
        return VectorStore.load(INDEX)
    docs = load_documents(DOCS)
    chunks = chunk_documents(docs, strategy="markdown")
    store = VectorStore()
    store.add_chunks(chunks)
    store.save(INDEX)
    return store


def search_docs(query: str, top_k: int = 4) -> dict[str, Any]:
    """Tool implementation — always returns JSON-serializable dict."""
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "query is required"}
    try:
        k = max(1, min(int(top_k), 8))
    except (TypeError, ValueError):
        k = 4
    store = ensure_store()
    hits = store.search(q, top_k=k)
    results = [
        {
            "score": round(score, 4),
            "chunk_id": item.chunk.chunk_id,
            "doc_id": item.chunk.doc_id,
            "source": item.chunk.source,
            "text": item.chunk.text,
        }
        for score, item in hits
    ]
    return {"ok": True, "query": q, "results": results}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="?", default="How does MCP relate to tool use?")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--answer", action="store_true", help="Also generate a grounded answer")
    parser.add_argument("--provider", default=None)
    parser.add_argument("--schema", action="store_true", help="Print OpenAI tool schema JSON")
    args = parser.parse_args()

    if args.schema:
        print(json.dumps(SEARCH_DOCS_SCHEMA, indent=2))
        return

    payload = search_docs(args.query, top_k=args.top_k)
    print(json.dumps(payload, indent=2)[:2000])
    if args.answer and payload.get("ok"):
        answer = answer_with_context(args.query, payload["results"], provider=args.provider)
        print("\nGrounded answer:\n", answer)


if __name__ == "__main__":
    main()
