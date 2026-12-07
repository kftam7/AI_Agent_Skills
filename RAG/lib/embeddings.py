"""
Embedding backends for Week 4.

Default: local hashed TF-IDF-style vectors (no API key).
Optional: xAI embeddings when EMBEDDING_PROVIDER=xai and XAI_API_KEY is set.

DeepSeek currently has no public embeddings endpoint — use local or xAI for vectors,
then DeepSeek/MiniMax/Grok for generation.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
from collections import Counter
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv(*_a, **_k):  # type: ignore
        return False

_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_ROOT / ".env")
load_dotenv()

TOKEN_RE = re.compile(r"[a-z0-9_]+", re.I)
DEFAULT_DIM = 256


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def _hash_index(token: str, dim: int) -> int:
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % dim


def local_embed(text: str, dim: int = DEFAULT_DIM, prefix: str = "") -> list[float]:
    """
    Lightweight educational embedding: hashed bag-of-words with TF weighting.
    Similar texts → higher cosine similarity. Good enough to learn RAG mechanics.
    """
    body = f"{prefix}{text}".strip()
    counts = Counter(tokenize(body))
    vec = [0.0] * dim
    if not counts:
        return vec
    for tok, tf in counts.items():
        idx = _hash_index(tok, dim)
        # simple tf * signed hash bit for a bit more separation
        sign = 1.0 if int(hashlib.md5(tok.encode()).hexdigest()[:2], 16) % 2 == 0 else -1.0
        vec[idx] += sign * (1.0 + math.log(tf))
    return l2_normalize(vec)


def l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0:
        return vec
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


def xai_embed(texts: list[str], *, is_query: bool = False) -> list[list[float]]:
    from openai import OpenAI

    api_key = (os.getenv("XAI_API_KEY") or "").strip().strip("'\"")
    if not api_key or api_key.startswith("your_"):
        raise RuntimeError("XAI_API_KEY missing for EMBEDDING_PROVIDER=xai")
    model = os.getenv("XAI_EMBED_MODEL", "v1")
    client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1", timeout=60.0)
    prefixed = [
        (("query: " if is_query else "passage: ") + t.strip()) for t in texts
    ]
    resp = client.embeddings.create(model=model, input=prefixed, encoding_format="float")
    ordered = sorted(resp.data, key=lambda d: d.index)
    return [list(d.embedding) for d in ordered]


def embed_texts(texts: list[str], *, is_query: bool = False) -> list[list[float]]:
    provider = (os.getenv("EMBEDDING_PROVIDER") or "local").strip().lower()
    if provider in ("xai", "grok"):
        return xai_embed(texts, is_query=is_query)
    prefix = "query: " if is_query else "passage: "
    return [local_embed(t, prefix=prefix) for t in texts]


def embed_one(text: str, *, is_query: bool = False) -> list[float]:
    return embed_texts([text], is_query=is_query)[0]
