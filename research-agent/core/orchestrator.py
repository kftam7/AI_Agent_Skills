"""ResearchAgent orchestrator: topic + tools + LLM tool loop + evidence pack."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.registry import get_tools_for_topic

from .evidence import (
    URL_RE,
    SourceRecord,
    classify_url,
    claims_to_dicts,
    extract_claim_candidates,
    format_evidence_appendix,
    harvest_sources_from_tool_payload,
    merge_sources,
    score_claim,
    sources_to_dicts,
)
from .llm_client import LLMClient
from .memory import ResearchMemory, format_delta_section
from .output_formatter import format_research_note, split_sections
from .run_pack import write_run_pack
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


@dataclass
class ResearchResult:
    """Full artifact from one research run (more than chat text)."""

    markdown: str
    run_dir: Path
    provider: str
    topic_id: str
    query: str
    sources: list[dict[str, Any]] = field(default_factory=list)
    claims: list[dict[str, Any]] = field(default_factory=list)
    claim_counts: dict[str, int] = field(default_factory=dict)
    source_tier_counts: dict[str, int] = field(default_factory=dict)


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

    Differentiator vs plain chat: tools + evidence board + run pack + memory.
    """

    def __init__(
        self,
        topic_id: str,
        llm_provider: str = "grok",
        *,
        use_memory: bool = True,
        outputs_dir: Path | None = None,
    ) -> None:
        self.topic = load_topic(topic_id)
        self.llm = LLMClient(provider=llm_provider)
        self.tools = get_tools_for_topic(self.topic)
        self.runner = ToolRunner(self.tools)
        self.outputs_dir = outputs_dir or OUTPUTS
        self.tracer = Tracer(self.outputs_dir)
        self.tracer.set_topic(self.topic.topic_id)
        self.provider = llm_provider
        self.use_memory = use_memory
        self.memory = ResearchMemory(self.outputs_dir)

    def _system_prompt(self, query: str) -> str:
        base = PROMPTS.read_text(encoding="utf-8").strip()
        entities = ", ".join(self.topic.entities) or "(none listed)"
        focus = ", ".join(self.topic.focus_areas) or "(none listed)"
        additions = self.topic.system_prompt_additions
        memory_block = ""
        if self.use_memory:
            memory_block = self.memory.memory_context_block(
                self.topic.topic_id, query
            )
        return (
            f"{base}\n\n"
            f"Active topic: {self.topic.name} (`{self.topic.topic_id}`)\n"
            f"Description: {self.topic.description}\n"
            f"Entities: {entities}\n"
            f"Focus areas: {focus}\n"
            + (f"\nTopic-specific guidance:\n{additions}\n" if additions else "")
            + (f"\n{memory_block}\n" if memory_block else "")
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

    def research(self, query: str) -> ResearchResult:
        """
        Run the research loop and return a ResearchResult (note + evidence pack).
        """
        query = (query or "").strip()
        if not query:
            raise ValueError("query must be a non-empty string")

        self.tracer.log("user_query", query=query, provider=self.provider)
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self._system_prompt(query)},
            {"role": "user", "content": query},
        ]
        tool_schemas = self.runner.schemas() or None
        final_text = ""
        saw_tool_result = False
        harvested: list[SourceRecord] = []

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
                harvested.extend(harvest_sources_from_tool_payload(result))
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

        markdown = format_research_note(
            self.topic, query, final_text or "(empty)"
        )
        sections = split_sections(final_text or "")
        findings = sections.get("findings") or ""
        summary = sections.get("summary") or final_text or ""

        prose_urls = [
            SourceRecord(
                url=match.rstrip(".,;"),
                title="",
                snippet="",
                tier=classify_url(match.rstrip(".,;")),
                via_tool=False,
            )
            for match in URL_RE.findall(markdown)
        ]
        sources = merge_sources(harvested, prose_urls)

        claims = [
            score_claim(text, sources)
            for text in extract_claim_candidates(findings or summary)
        ]
        evidence_md = format_evidence_appendix(sources, claims)
        prior = self.memory.prior_for_query(self.topic.topic_id, query)
        continuity_md = format_delta_section(prior, summary)
        markdown = markdown.rstrip() + "\n\n" + evidence_md + "\n" + continuity_md

        source_dicts = sources_to_dicts(sources)
        claim_dicts = claims_to_dicts(claims)
        claim_counts: dict[str, int] = {}
        for c in claim_dicts:
            claim_counts[c["status"]] = claim_counts.get(c["status"], 0) + 1
        tier_counts: dict[str, int] = {}
        for s in source_dicts:
            tier_counts[s["tier"]] = tier_counts.get(s["tier"], 0) + 1

        run_dir = write_run_pack(
            self.outputs_dir,
            topic_id=self.topic.topic_id,
            topic_name=self.topic.name,
            query=query,
            provider=self.provider,
            markdown=markdown,
            sources=source_dicts,
            claims=claim_dicts,
            trace_path=self.tracer.path,
            summary_preview=summary.strip()[:500],
        )
        meta_path = run_dir / "meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        self.memory.record(meta, run_dir)

        self.tracer.log(
            "final_answer",
            query=query,
            run_dir=str(run_dir),
            answer_preview=(final_text or "")[:2000],
            claim_counts=claim_counts,
            source_tier_counts=tier_counts,
        )
        return ResearchResult(
            markdown=markdown,
            run_dir=run_dir,
            provider=self.provider,
            topic_id=self.topic.topic_id,
            query=query,
            sources=source_dicts,
            claims=claim_dicts,
            claim_counts=claim_counts,
            source_tier_counts=tier_counts,
        )
