"""Register tools by name and filter them per topic config."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .base import BaseTool
from .web_search import WebSearchTool

if TYPE_CHECKING:
    from core.topic_loader import TopicConfig

# Global name → factory/instance registry
_REGISTRY: dict[str, BaseTool] = {
    WebSearchTool.name: WebSearchTool(),
}


def register_tool(tool: BaseTool) -> None:
    """Register (or replace) a tool instance by name."""
    if not tool.name:
        raise ValueError("tool.name must be set before registration")
    _REGISTRY[tool.name] = tool


def list_registered_tools() -> list[str]:
    """Return all registered tool names."""
    return sorted(_REGISTRY)


def get_tools_for_topic(topic: TopicConfig) -> list[BaseTool]:
    """
    Return only the tools listed on the topic config.

    Unknown tool names raise a clear error so misconfigured YAML is obvious.
    """
    selected: list[BaseTool] = []
    for name in topic.tools:
        tool = _REGISTRY.get(name)
        if tool is None:
            known = ", ".join(list_registered_tools()) or "(none)"
            raise KeyError(
                f"Topic '{topic.topic_id}' requests unknown tool '{name}'. "
                f"Registered tools: {known}"
            )
        selected.append(tool)
    return selected
