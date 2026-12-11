"""OpenAI-compatible LLM client for Grok (xAI) and DeepSeek."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

PROVIDERS: dict[str, dict[str, str]] = {
    "grok": {
        "api_key_env": "GROK_API_KEY",
        "fallback_key_env": "XAI_API_KEY",
        "base_url": "https://api.x.ai/v1",
        "default_model": "grok-4.7",
        "model_env": "GROK_MODEL",
    },
    "deepseek": {
        "api_key_env": "DEEPSEEK_API_KEY",
        "base_url": "https://api.deepseek.com",
        "default_model": "deepseek-chat",
        "model_env": "DEEPSEEK_MODEL",
    },
}


def _clean(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        value = value[1:-1].strip()
    return value


class LLMClient:
    """Thin OpenAI-compatible chat client with tool-calling support."""

    def __init__(self, provider: str = "grok") -> None:
        provider = (provider or "grok").strip().lower()
        if provider not in PROVIDERS:
            raise ValueError(
                f"Unsupported provider '{provider}'. Choose: {', '.join(PROVIDERS)}"
            )
        self.provider = provider
        cfg = PROVIDERS[provider]
        api_key = _clean(os.getenv(cfg["api_key_env"], ""))
        if (not api_key or api_key.startswith("your_")) and cfg.get("fallback_key_env"):
            api_key = _clean(os.getenv(cfg["fallback_key_env"], ""))
        if not api_key or api_key.startswith("your_"):
            hint = cfg["api_key_env"]
            if cfg.get("fallback_key_env"):
                hint = f"{cfg['api_key_env']} (or {cfg['fallback_key_env']})"
            raise RuntimeError(
                f"Missing API key for provider '{provider}'. Set {hint} in .env"
            )
        self.default_model = _clean(
            os.getenv(cfg["model_env"], cfg["default_model"])
        ) or cfg["default_model"]
        self._client = OpenAI(
            api_key=api_key,
            base_url=cfg["base_url"],
            timeout=180.0,
        )

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        model: str | None = None,
    ) -> Any:
        """
        Call chat completions.

        Returns the OpenAI SDK response object (supports tool calls).
        """
        kwargs: dict[str, Any] = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": 0.2,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        return self._client.chat.completions.create(**kwargs)
