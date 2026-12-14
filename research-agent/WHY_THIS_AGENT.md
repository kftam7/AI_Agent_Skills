# Why this agent (not just ChatGPT / Grok chat)

Buy-in pitch for stakeholders who say: *“I can ask Grok to write that report.”*

## The real product

| ChatGPT / Grok chat | This agent |
|---|---|
| One opaque answer | **Research pack** you can email: `note.md` + `claims.json` + `sources.json` + `trace.jsonl` |
| Prompt forgotten next week | **Topic YAML** — same entities/focus/rules every run |
| No audit trail | **JSONL trace** of tool calls and results |
| “Trust me” numbers | **Claim ledger** marked `supported` / `unverified` against tool evidence |
| One model sample | **`--compare deepseek,minimax`** — same tools, scoreboard of agreement |
| Amnesia | **Local memory** — prior runs injected; continuity section vs last pack |

## Justifications (use these in demos)

1. **Defensibility.** A manager can open `claims.json` and see which bullets are grounded in tool snippets vs hand-wavy. Chat cannot show that ledger.
2. **Process control.** Switching `uranium_ai_power` → `cooling` does not require rewriting a mega-prompt. Config owns domain differences; core stays fixed.
3. **Vendor leverage.** Same pipeline across DeepSeek / MiniMax / Grok. Compare quality and cost without changing the research method.
4. **Institutional memory.** Re-running last month’s question shows continuity and a pack history (`--history`). Chats rot in sidebars.
5. **Extensibility.** Next buy: filings PDF tool, price feed, MCP — still the same orchestrator. A chat product does not become your system of record.

## What this is *not*

- Not a smarter model than Grok.
- Not a substitute for reading primary filings.
- Not valuable for a one-off curiosity question with no reuse.

**One-liner:** *Chat generates text. This agent generates a defendable research artifact.*
