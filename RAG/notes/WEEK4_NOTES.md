# Week 4 notes — RAG (fill this in)

## 60-second explanation

> RAG = retrieve relevant chunks from my docs → put them in the prompt → generate.  
> Embeddings turn text into vectors; cosine similarity finds nearest neighbors.  
> Chunk size is a trade-off between context and noise.

## Day 1 — embeddings

- Backend used: local / xai
- Highest similarity pair I saw: …
- Lowest: …

## Day 2 — chunking

| Strategy | What worked | What failed |
|---|---|---|
| fixed | | |
| paragraph | | |
| markdown | | |

## Day 3 — with vs without context

Question: …
- RAG answer: …
- Bare LLM answer: …
- Which was more trustworthy? …

## Day 4 — SQL + docs

- Price came from: table / docs
- Dishwasher safety came from: …

## Day 5 — quality knobs

- Best chunk setting: …
- Did min_score filtering help? …

## Day 6 — link to tools/MCP

- How I would register `search_docs` in the agent or MCP: …

## Day 7 — eval

- Ran `day07_run_eval.py`: yes/no
- Failures to revisit: …

## Trade-offs I can defend

- Chunk size: …
- top_k: …
- Grounded prompt vs creative prompt: …
