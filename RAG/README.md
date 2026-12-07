# Week 4 — RAG (Retrieval-Augmented Generation)

Build a practical RAG pipeline over **your own lab documents**, generate with **DeepSeek / MiniMax / Grok**, and learn embeddings + light SQL without a heavy framework.

## Why embeddings are “local by default”

DeepSeek chat is great for **generation**, but DeepSeek does **not** currently ship a public embeddings API. This lab therefore:

- **Embeds** with a local hashed TF-IDF-style vectorizer (always works), or optional `EMBEDDING_PROVIDER=xai` (Grok embeddings model `v1`)
- **Generates** with your existing chat providers (`RAG_PROVIDER` / `--provider`)

That split is itself an interview talking point.

---

## Setup

```bash
cd RAG
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# reuse repo-root .env (DEEPSEEK_API_KEY, optional XAI_API_KEY / MINIMAX_API_KEY)
```

Sample corpus lives in `data/docs/` (RAG basics, tool/MCP notes, providers, Aurora product notes).

---

## Daily scripts

| Day | Script | What you practice |
|---|---|---|
| 1 | `day01_embeddings.py` | Embeddings + cosine similarity |
| 2 | `day02_chunk_retrieve.py` | Chunk strategies + top-k retrieval |
| 3 | `day03_rag_pipeline.py` | Full RAG vs pure LLM answers |
| 4 | `day04_hybrid_sql_rag.py` | SQLite pricing + vector docs |
| 5 | `day05_improve_quality.py` | Overlap, filters, grounded prompts |
| 6 | `day06_search_docs_tool.py` | Retrieval as an agent/MCP tool |
| 7 | `day07_run_eval.py` + `tests/questions.json` | Evidence pack |

### Commands

```bash
# Day 1 (no LLM key required for local embeddings)
python day01_embeddings.py

# Day 2
python day02_chunk_retrieve.py

# Day 3 — needs chat API key
python day03_rag_pipeline.py "What problems does RAG solve?"
python day03_rag_pipeline.py "Is the Aurora Bottle dishwasher-safe?" --provider deepseek

# Day 4
python day04_hybrid_sql_rag.py --reset-db

# Day 5
python day05_improve_quality.py

# Day 6 — tool surface
python day06_search_docs_tool.py "How does MCP relate to tool use?" --answer
python day06_search_docs_tool.py --schema

# Day 7 — eval suite (API calls)
python day07_run_eval.py --provider deepseek --skip-bare
```

Optional xAI embeddings:

```bash
export EMBEDDING_PROVIDER=xai   # requires working XAI_API_KEY
python day01_embeddings.py
```

---

## Pipeline diagram

```
data/docs/*.md
    → chunk (fixed | paragraph | markdown)
    → embed (local or xAI)
    → VectorStore (memory / lab_output/index.json)
                    ↗
question → embed → retrieve top-k → grounded prompt → LLM answer
                                      ↘ optional SQLite rows (Day 4)
```

---

## Success checklist

- [ ] Explain chunking, embeddings, retrieval, generation in ≤60 seconds (`CONCEPTS.md`)
- [ ] Working script answers over `data/docs` with DeepSeek/MiniMax/Grok
- [ ] Compared at least one question **with vs without** retrieved context
- [ ] Notes on chunk size / top_k trade-offs (`notes/WEEK4_NOTES.md`)
- [ ] `search_docs` tool demo’d (bridge to Weeks 2–3)
- [ ] Eval questions run or reviewed (`tests/questions.json`)

---

## Layout

```
RAG/
  CONCEPTS.md
  README.md
  data/docs/           # your corpus (extend with data4agents notes anytime)
  lib/                 # embeddings, chunking, store, generate
  day01_… day07_…
  tests/questions.json
  notes/WEEK4_NOTES.md
  lab_output/          # indexes, sqlite, eval JSON (gitignored)
```

Drop additional `.md` / `.txt` files into `data/docs/` and rebuild with `day03_rag_pipeline.py --rebuild`.
