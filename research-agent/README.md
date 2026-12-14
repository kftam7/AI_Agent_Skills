# Modular Research Agent

Fixed core (orchestrator, tools, formatter, tracing) + **swappable topic YAML layers**.  
Supports **Grok (xAI)**, **DeepSeek**, and **MiniMax** via an OpenAI-compatible client.

Implements the *Modular Research Agent* technical specification in this repo.

## Setup

```bash
cd research-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# set GROK_API_KEY, DEEPSEEK_API_KEY, and/or MINIMAX_API_KEY
```

Notes:
- `GROK_API_KEY` may fall back to `XAI_API_KEY`.
- For MiniMax China keys use `MINIMAX_REGION=cn` (host `api.minimaxi.com`).
- Optional search: set `TAVILY_API_KEY` or `BRAVE_API_KEY` for live web results.
  Without them, `web_search` falls back to DuckDuckGo Instant Answer → Wikipedia
  (fine for demos; weak for current filings/news).

## Usage

```bash
python main.py \
  --topic uranium_ai_power \
  --query "What is the current uranium supply outlook for AI data centers?" \
  --provider minimax
```

Switch topics without touching core code:

```bash
python main.py --topic cooling --query "Who leads liquid cooling for AI racks?" --provider deepseek
python main.py --topic grid_equipment --query "What are transformer lead times?" --provider minimax
```

## Architecture

```
main.py
  → ResearchAgent (core/orchestrator.py)
       → load_topic (YAML)
       → LLMClient (grok | deepseek | minimax)
       → get_tools_for_topic → ToolRunner loop (max 5)
       → output_formatter → outputs/*.md
       → tracer → outputs/trace_*.jsonl
```

| Layer | Role |
|---|---|
| `core/` | Topic-agnostic runtime |
| `topics/*.yaml` | Entities, focus areas, tools, prompt additions |
| `tools/` | Base interface + registry + `web_search` |
| `prompts/system_prompt.md` | Shared rules; topic additions appended |

## Tests

```bash
python -m unittest tests/test_topic_switch.py -v
```

## Outputs

- Research notes: `outputs/{topic_id}_{timestamp}.md`
- Traces: `outputs/trace_{timestamp}.jsonl`
