"""In-memory / JSON vector store for Week 4 (no heavy vector DB required)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .chunking import Chunk
from .embeddings import cosine, embed_one, embed_texts


@dataclass
class StoredChunk:
    chunk: Chunk
    embedding: list[float]

    def to_dict(self) -> dict[str, Any]:
        return {"chunk": self.chunk.to_dict(), "embedding": self.embedding}


class VectorStore:
    def __init__(self) -> None:
        self.items: list[StoredChunk] = []

    def add_chunks(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        vectors = embed_texts([c.text for c in chunks], is_query=False)
        for chunk, emb in zip(chunks, vectors):
            self.items.append(StoredChunk(chunk=chunk, embedding=emb))

    def search(self, query: str, top_k: int = 4) -> list[tuple[float, StoredChunk]]:
        if not self.items:
            return []
        q = embed_one(query, is_query=True)
        scored = [(cosine(q, item.embedding), item) for item in self.items]
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[: max(1, top_k)]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = [item.to_dict() for item in self.items]
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "VectorStore":
        store = cls()
        raw = json.loads(path.read_text(encoding="utf-8"))
        from .chunking import Chunk as ChunkCls

        for row in raw:
            c = row["chunk"]
            chunk = ChunkCls(**c)
            store.items.append(StoredChunk(chunk=chunk, embedding=list(row["embedding"])))
        return store
