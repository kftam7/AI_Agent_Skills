# Week 4 concepts (plain language)

## What RAG solves

LLMs are great writers but unreliable librarians. They can:

- invent facts (**hallucination**)
- miss updates after training (**outdated knowledge**)
- know nothing about **your private docs**

RAG adds a library card: **look up first, then write**.

## The four words you must own

| Term | Plain meaning |
|---|---|
| **Chunking** | Cut documents into pieces small enough to search, big enough to keep meaning. |
| **Embedding** | Turn text into a vector (list of numbers) so “similar meaning” ≈ “nearby vectors”. |
| **Retrieval** | Embed the question, find the nearest document chunks (top-k). |
| **Generation** | Ask the LLM to answer using those chunks as evidence. |

## Cosine similarity

If two vectors point the same way, cosine ≈ 1. Opposite ≈ -1 (or 0 for sparse positive spaces). Retrieval ranks chunks by this score.

## With vs without context

| Mode | Behavior |
|---|---|
| Pure LLM | Answers from parametric memory — fluent, may invent |
| RAG-grounded | Answers constrained to retrieved text — should cite / admit gaps |

## Hybrid (Day 4)

Unstructured docs (vector search) + structured tables (SQL) cover different question types: “what does the policy say?” vs “what is the price?”

## Link to earlier weeks

`search_docs` is just another **tool**. Agents (Week 2) and MCP (Week 3) can call it the same way they call `calculate`.
