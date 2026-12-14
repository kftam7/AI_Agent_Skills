# Modular Research Agent

Fixed core (orchestrator, tools, formatter, tracing) + **swappable topic YAML layers**.  
Supports **Grok (xAI)**, **DeepSeek**, and **MiniMax**.

**Not just a chat wrapper** — each run writes a defendable research pack (note + claims + sources + trace).  
See [`WHY_THIS_AGENT.md`](WHY_THIS_AGENT.md) for stakeholder buy-in justifications.

## Setup

```bash
cd research-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# set DEEPSEEK_API_KEY and/or MINIMAX_API_KEY (and GROK if you use it)
```

Notes:
- `GROK_API_KEY` may fall back to `XAI_API_KEY`.
- For MiniMax China keys use `MINIMAX_REGION=cn`.
- **Free search by default** via `ddgs` (DuckDuckGo). Optional: `TAVILY_API_KEY` / `BRAVE_API_KEY`.

## Usage

```bash
python main.py \
  --topic uranium_ai_power \
  --query "What is the current uranium supply outlook for AI data centers?" \
  --provider deepseek
```

**What you get beyond the Markdown printout**

```
outputs/runs/<topic>_<timestamp>/
  note.md          # research note + evidence board + continuity
  claims.json      # supported vs unverified claim ledger
  sources.json     # URLs with primary/secondary/encyclopedia tiers
  trace.jsonl      # tool calls / results (audit trail)
  meta.json        # run metadata
```

### Provider compare (chat cannot do this)

```bash
python main.py --topic uranium_ai_power --query "..." --compare deepseek,minimax
```

### Memory / history

```bash
python main.py --history --topic uranium_ai_power
python main.py ... --no-use-memory   # disable prior-run injection
```

### Topic switch (no core changes)

```bash
python main.py --topic cooling --query "Who leads liquid cooling for AI racks?" --provider deepseek
python main.py --topic grid_equipment --query "What are transformer lead times?" --provider minimax
```

## Architecture

```
main.py
  → ResearchAgent
       → load_topic (YAML)
       → memory (optional prior packs)
       → LLMClient (grok | deepseek | minimax)
       → tools → ToolRunner loop
       → evidence board (claims + source tiers)
       → run pack under outputs/runs/
```

## Tests

```bash
python -m unittest tests/test_topic_switch.py tests/test_evidence.py -v
```
