"""Base tool interface for the research agent."""

from __future__ import annotations

from typing import Any


class BaseTool:
    """
    Minimal tool contract used by the registry and tool runner.

    Subclasses set ``name``, ``description``, and JSON-schema ``parameters``,
    and implement ``run``.
    """

    name: str = ""
    description: str = ""
    parameters: dict[str, Any] = {}

    def run(self, **kwargs: Any) -> str:
        """Execute the tool and return a string result for the model."""
        raise NotImplementedError

    def openai_tool_schema(self) -> dict[str, Any]:
        """Return an OpenAI-compatible function tool schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
                or {"type": "object", "properties": {}, "additionalProperties": False},
            },
        }
