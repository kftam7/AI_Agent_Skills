"""LLM generation helpers — DeepSeek / MiniMax / Grok via OpenAI-compatible chat."""

from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv(*_a, **_k):  # type: ignore
        return False

from openai import OpenAI

_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_ROOT / ".env")
load_dotenv()

# Reuse provider patterns from tool_using_agent when available
_TOOL_AGENT = _ROOT / "tool_using_agent"
if str(_TOOL_AGENT) not in sys.path:
    sys.path.insert(0, str(_TOOL_AGENT))

try:
    from providers import chat_kwargs, get_client  # type: ignore
except Exception:  # noqa: BLE001
    get_client = None  # type: ignore
    chat_kwargs = None  # type: ignore


GROUNDED_SYSTEM = (
    "Role: careful research assistant.\n"
    "Rules:\n"
    "1) Use ONLY the provided context for factual claims.\n"
    "2) If the context is insufficient, say \"I don't know based on the docs.\"\n"
    "3) Cite sources using [source: <path or doc_id>] when you use a chunk.\n"
    "4) Be concise."
)

BARE_SYSTEM = (
    "Role: helpful assistant. Answer briefly. "
    "If unsure, you may still guess — this mode is for contrast with RAG."
)


def chat(
    messages: list[dict],
    *,
    provider: str | None = None,
    temperature: float = 0.2,
) -> str:
    provider = (provider or os.getenv("RAG_PROVIDER") or os.getenv("AGENT_PROVIDER") or "deepseek").strip()
    if get_client is not None:
        client, model, cfg = get_client(provider)
        extra = chat_kwargs(provider, cfg) if chat_kwargs else {}
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            **extra,
        )
        return (resp.choices[0].message.content or "").strip()

    # Fallback minimal DeepSeek client
    api_key = (os.getenv("DEEPSEEK_API_KEY") or "").strip()
    if not api_key:
        raise SystemExit("Missing DEEPSEEK_API_KEY (or install tool_using_agent providers).")
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com", timeout=120.0)
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    resp = client.chat.completions.create(model=model, messages=messages, temperature=temperature)
    return (resp.choices[0].message.content or "").strip()


def answer_with_context(question: str, contexts: list[dict], *, provider: str | None = None) -> str:
    blocks = []
    for i, ctx in enumerate(contexts, 1):
        src = ctx.get("source") or ctx.get("doc_id") or f"chunk-{i}"
        blocks.append(f"[{i}] source={src}\n{ctx.get('text', '')}")
    context_blob = "\n\n".join(blocks) if blocks else "(no context retrieved)"
    messages = [
        {"role": "system", "content": GROUNDED_SYSTEM},
        {
            "role": "user",
            "content": f"Context:\n{context_blob}\n\nQuestion: {question}",
        },
    ]
    return chat(messages, provider=provider)


def answer_without_context(question: str, *, provider: str | None = None) -> str:
    messages = [
        {"role": "system", "content": BARE_SYSTEM},
        {"role": "user", "content": question},
    ]
    return chat(messages, provider=provider)
