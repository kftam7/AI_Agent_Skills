#!/usr/bin/env python3
"""
Day 1 — Embeddings literacy.

Generate vectors for a few short texts and print pairwise cosine similarity.
Default embedding backend is local (no API). Set EMBEDDING_PROVIDER=xai to use Grok embeddings.
"""

from __future__ import annotations

import os
from itertools import combinations

from lib.embeddings import cosine, embed_texts

TEXTS = [
    "RAG retrieves documents before the model answers.",
    "Retrieval-augmented generation grounds answers in your files.",
    "A calculator tool evaluates arithmetic expressions safely.",
    "MCP lets Cursor call tools on an external server.",
    "Stainless steel water bottle with two-year warranty.",
    "The weather in Tokyo is measured in Celsius.",
    "Embeddings map text into vectors for similarity search.",
    "Cosine similarity is high when two vectors point the same way.",
]


def main() -> None:
    provider = os.getenv("EMBEDDING_PROVIDER", "local")
    print(f"EMBEDDING_PROVIDER={provider}")
    print("Embedding texts…\n")
    vectors = embed_texts(TEXTS, is_query=False)
    for i, (t, v) in enumerate(zip(TEXTS, vectors)):
        preview = ", ".join(f"{x:.3f}" for x in v[:6])
        print(f"[{i}] dim={len(v)} first6=[{preview}]")
        print(f"    {t}\n")

    print("Pairwise cosine similarity (higher ≈ more related):\n")
    pairs = []
    for i, j in combinations(range(len(TEXTS)), 2):
        score = cosine(vectors[i], vectors[j])
        pairs.append((score, i, j))
    pairs.sort(reverse=True)
    for score, i, j in pairs[:10]:
        print(f"{score:.3f}  [{i}]↔[{j}]")
        print(f"       A: {TEXTS[i]}")
        print(f"       B: {TEXTS[j]}\n")

    print("Expected pattern: RAG sentences cluster; bottle/weather are less related to MCP.")


if __name__ == "__main__":
    main()
