"""Chunking strategies for Week 4 Day 2+."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    source: str
    text: str
    strategy: str
    index: int

    def to_dict(self) -> dict:
        return asdict(self)


def load_documents(docs_dir: Path) -> list[dict]:
    docs: list[dict] = []
    for path in sorted(docs_dir.glob("**/*")):
        if path.suffix.lower() not in {".md", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            continue
        docs.append({"doc_id": path.stem, "source": str(path), "text": text})
    return docs


def chunk_fixed(text: str, size: int = 400, overlap: int = 80) -> list[str]:
    if size <= 0:
        raise ValueError("size must be > 0")
    overlap = max(0, min(overlap, size - 1))
    chunks: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(n, start + size)
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        start = end - overlap
    return chunks


def chunk_paragraphs(text: str, max_chars: int = 600) -> list[str]:
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    buf = ""
    for p in paras:
        if not buf:
            buf = p
        elif len(buf) + 2 + len(p) <= max_chars:
            buf = f"{buf}\n\n{p}"
        else:
            chunks.append(buf)
            buf = p
    if buf:
        chunks.append(buf)
    return chunks


def chunk_markdown_sections(text: str) -> list[str]:
    """Split on markdown headings (# .. ######)."""
    lines = text.splitlines()
    sections: list[str] = []
    buf: list[str] = []
    for line in lines:
        if line.startswith("#") and buf:
            sections.append("\n".join(buf).strip())
            buf = [line]
        else:
            buf.append(line)
    if buf:
        sections.append("\n".join(buf).strip())
    return [s for s in sections if s]


STRATEGIES = {
    "fixed": lambda text, **kw: chunk_fixed(
        text, size=int(kw.get("size", 400)), overlap=int(kw.get("overlap", 80))
    ),
    "paragraph": lambda text, **kw: chunk_paragraphs(
        text, max_chars=int(kw.get("max_chars", 600))
    ),
    "markdown": lambda text, **kw: chunk_markdown_sections(text),
}


def chunk_documents(
    docs: list[dict],
    strategy: str = "markdown",
    **kwargs,
) -> list[Chunk]:
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy {strategy!r}; choose {list(STRATEGIES)}")
    out: list[Chunk] = []
    for doc in docs:
        pieces = STRATEGIES[strategy](doc["text"], **kwargs)
        for i, piece in enumerate(pieces):
            out.append(
                Chunk(
                    chunk_id=f"{doc['doc_id']}::{i}",
                    doc_id=doc["doc_id"],
                    source=doc["source"],
                    text=piece,
                    strategy=strategy,
                    index=i,
                )
            )
    return out
