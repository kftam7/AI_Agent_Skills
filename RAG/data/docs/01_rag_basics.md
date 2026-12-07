# RAG Basics (AI Agent Skills)

Retrieval-Augmented Generation (RAG) improves LLM answers by first retrieving relevant text from your documents, then asking the model to answer using that text as context.

## Problems RAG solves

1. **Hallucination** — models invent plausible facts. Grounding answers in retrieved passages reduces invention.
2. **Outdated knowledge** — training data has a cutoff. Your docs can be updated anytime.
3. **Private / proprietary data** — product notes, pricing, internal APIs are not in the public model weights.

## Pipeline in one line

documents → chunk → embed → store → (question → embed → retrieve top-k) → prompt LLM with chunks + question → answer

## Chunking

A chunk is a small piece of a document. Too small → missing context. Too large → noisy retrieval and wasted tokens. Overlap between chunks helps keep sentences that straddled a boundary.

## Embeddings

An embedding is a list of numbers that represents meaning. Similar texts have vectors that point in similar directions (high cosine similarity).

## Generation

The LLM still writes the answer. RAG does not replace the model — it feeds it better evidence.
