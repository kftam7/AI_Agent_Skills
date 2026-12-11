"""Execute tool calls returned by the LLM."""

from __future__ import annotations

import json
from typing import Any

from tools.base import BaseTool


class ToolRunner:
    """Look up tools by name and run them with JSON arguments from the model."""

    def __init__(self, tools: list[BaseTool]) -> None:
        self._by_name = {t.name: t for t in tools}

    def schemas(self) -> list[dict[str, Any]]:
        """OpenAI-compatible tool schemas for the active tool set."""
        return [t.openai_tool_schema() for t in self._by_name.values()]

    def run(self, name: str, arguments_json: str) -> str:
        """
        Execute one tool call.

        Always returns a string (JSON on errors) so the agent loop can continue.
        """
        tool = self._by_name.get(name)
        if tool is None:
            return json.dumps({"ok": False, "error": f"unknown or disabled tool: {name}"})
        try:
            args = json.loads(arguments_json) if arguments_json else {}
            if not isinstance(args, dict):
                return json.dumps({"ok": False, "error": "arguments must be a JSON object"})
        except json.JSONDecodeError as exc:
            return json.dumps({"ok": False, "error": f"invalid JSON arguments: {exc}"})
        try:
            return tool.run(**args)
        except TypeError as exc:
            return json.dumps({"ok": False, "error": f"bad tool arguments: {exc}"})
        except Exception as exc:  # noqa: BLE001
            return json.dumps(
                {"ok": False, "error": f"tool crashed: {type(exc).__name__}: {exc}"}
            )
