"""ResearchAgent orchestrator: topic + tools + LLM tool loop + formatted output."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from tools.registry import get_tools_for_topic

from .llm_client import LLMClient
from .output_formatter import format_research_note, save_research_note
from .topic_loader import load_topic
from .tool_runner import ToolRunner
from .tracer import Tracer

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts" / "system_prompt.md"
OUTPUTS = ROOT / "outputs"
MAX_TOOL_ITERATIONS = 5

_SYNTHESIS_NUDGE = (
    "Write the final research note now in Markdown with headings "
    "## Summary, ## Key Findings, ## Risks & Constraints, and ## Sources. "
    "Synthesize the tool results above into prose. "
    "Do not paste raw tool JSON. If tools returned no useful hits, say so clearly "
    "and note what remains unverified."
)


def _message_to_dict(message: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "role": message.role,
        "content": message.content,
    }
    tool_calls = getattr(message, "tool_calls", None)
    if tool_calls:
        data["tool_calls"] = [
            {
                "id": tc.id,
                "type": getattr(tc, "type", "function") or "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments or "{}",
                },
            }
            for tc in tool_calls
        ]
    return data


def _looks_like_raw_tool_payload(text: str) -> bool:
    """Detect when the model echoed tool JSON instead of writing a note."""
    s = (text or "").strip()
    if not s:
        return True
    if s.startswith("{") and ("\"ok\"" in s or "'ok'" in s) and "results" in s:
        return True
    if re.search(r'"ok"\s*:\s*(true|false)', s) and "results" in s:
        return True
    try:
        parsed = json.loads(s)
    except json.JSONDecodeError:
        return False
    return isinstance(parsed, dict) and ("ok" in parsed or "results" in parsed)


class ResearchAgent:
    """
    Fixed core agent with a swappable topic layer.

    Topic YAML selects description, focus areas, prompt additions, and tools.
    Core code stays topic-agnostic.
    """

    def __init__(self, topic_id: str, llm_provider: str = "grok") -> None:
        self.topic = load_topic(topic_id)
        self.llm = LLMClient(provider=llm_provider)
        self.tools = get_tools_for_topic(self.topic)
        self.runner = ToolRunner(self.tools)
        self.tracer = Tracer(OUTPUTS)
        self.tracer.set_topic(self.topic.topic_id)
        self.provider = llm_provider

    def _system_prompt(self) -> str:
        base = PROMPTS.read_text(encoding="utf-8").strip()
        entities = ", ".join(self.topic.entities) or "(none listed)"
        focus = ", ".join(self.topic.focus_areas) or "(none listed)"
        additions = self.topic.system_prompt_additions
        return (
            f"{base}\n\n"
            f"Active topic: {self.topic.name} (`{self.topic.topic_id}`)\n"
            f"Description: {self.topic.description}\n"
            f"Entities: {entities}\n"
            f"Focus areas: {focus}\n"
            + (f"\nTopic-specific guidance:\n{additions}\n" if additions else "")
        )

    def _force_synthesis(self, messages: list[dict[str, Any]]) -> str:
        """One tool-free turn that asks for a proper Markdown note."""
        messages.append({"role": "user", "content": _SYNTHESIS_NUDGE})
        response = self.llm.chat(messages, tools=None)
        choice = response.choices[0]
        message = choice.message
        messages.append(_message_to_dict(message))
        text = (message.content or "").strip()
        self.tracer.log(
            "synthesis_pass",
            finish_reason=choice.finish_reason,
            content_preview=text[:2000],
        )
        return text

    def research(self, query: str) -> str:
        """
        Run the research loop and return a Markdown research note.

        Steps: build messages → LLM(+tools) → tool loop → format → save → return.
        """
        query = (query or "").strip()
        if not query:
            raise ValueError("query must be a non-empty string")

        self.tracer.log("user_query", query=query, provider=self.provider)
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": query},
        ]
        tool_schemas = self.runner.schemas() or None
        final_text = ""
        saw_tool_result = False

        for iteration in range(1, MAX_TOOL_ITERATIONS + 1):
            response = self.llm.chat(messages, tools=tool_schemas)
            choice = response.choices[0]
            message = choice.message
            messages.append(_message_to_dict(message))
            tool_calls = getattr(message, "tool_calls", None) or []

            self.tracer.log(
                "llm_turn",
                iteration=iteration,
                finish_reason=choice.finish_reason,
                content=message.content,
                tool_calls=[
                    {
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                    for tc in tool_calls
                ],
            )

            if not tool_calls:
                final_text = (message.content or "").strip()
                break

            for tc in tool_calls:
                name = tc.function.name
                args = tc.function.arguments or "{}"
                result = self.runner.run(name, args)
                saw_tool_result = True
                self.tracer.log(
                    "tool_result",
                    iteration=iteration,
                    tool_call_id=tc.id,
                    name=name,
                    arguments=args,
                    result=result[:4000],
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    }
                )
        else:
            final_text = (
                (messages[-1].get("content") if messages else None)
                or "Stopped after max tool iterations without a final answer."
            )
            if isinstance(final_text, str):
                final_text = final_text.strip()
            else:
                final_text = str(final_text)

        if saw_tool_result and _looks_like_raw_tool_payload(final_text):
            final_text = self._force_synthesis(messages)

        markdown = format_research_note(self.topic, query, final_text or "(empty)")
        note_path = save_research_note(markdown, OUTPUTS, self.topic.topic_id)
        self.tracer.log(
            "final_answer",
            query=query,
            note_path=str(note_path),
            answer_preview=(final_text or "")[:2000],
        )
        return markdown
