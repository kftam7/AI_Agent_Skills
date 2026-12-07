#!/usr/bin/env python3
"""
Day 4 — Hybrid: vector RAG + light SQLite structured lookup.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from lib.chunking import chunk_documents, load_documents
from lib.generate import chat
from lib.store import VectorStore

HERE = Path(__file__).resolve().parent
DOCS = HERE / "data" / "docs"
DB = HERE / "lab_output" / "lab.sqlite"
INDEX = HERE / "lab_output" / "index.json"

SEED_ROWS = [
    # sku, name, price_usd, currency, in_stock, notes
    ("AURORA-750", "Aurora Bottle 750ml", 29.0, "USD", 1, "black/blue colors"),
    ("AURORA-SLEEVE", "Aurora Silicone Sleeve", 9.5, "USD", 1, "optional accessory"),
    ("AURORA-CAP", "Aurora Spare Cap", 4.0, "USD", 0, "backorder"),
]


def init_db(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("DROP TABLE IF EXISTS products")
    con.execute(
        """
        CREATE TABLE products (
            sku TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            price_usd REAL NOT NULL,
            currency TEXT NOT NULL,
            in_stock INTEGER NOT NULL,
            notes TEXT
        )
        """
    )
    con.executemany(
        "INSERT INTO products(sku, name, price_usd, currency, in_stock, notes) VALUES (?,?,?,?,?,?)",
        SEED_ROWS,
    )
    con.commit()
    con.close()


def sql_lookup(path: Path, query_hint: str) -> list[dict]:
    """Very small structured retrieval: keyword filter over name/notes/sku."""
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT * FROM products").fetchall()
    con.close()
    q = query_hint.lower()
    hits = []
    for r in rows:
        blob = f"{r['sku']} {r['name']} {r['notes']}".lower()
        if any(tok in blob for tok in q.split() if len(tok) > 2):
            hits.append(dict(r))
    # if nothing matched, return all as fallback for demo visibility
    return hits or [dict(r) for r in rows]


def ensure_index() -> VectorStore:
    if INDEX.exists():
        return VectorStore.load(INDEX)
    docs = load_documents(DOCS)
    chunks = chunk_documents(docs, strategy="markdown")
    store = VectorStore()
    store.add_chunks(chunks)
    store.save(INDEX)
    return store


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "question",
        nargs="?",
        default="What is the price of the Aurora Bottle, and is dishwasher safety documented?",
    )
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--provider", default=None)
    parser.add_argument("--reset-db", action="store_true")
    args = parser.parse_args()

    if args.reset_db or not DB.exists():
        init_db(DB)
        print(f"Seeded SQLite → {DB}")

    store = ensure_index()
    doc_hits = store.search(args.question, top_k=args.top_k)
    sql_hits = sql_lookup(DB, args.question)

    print("Vector hits:")
    for score, item in doc_hits:
        print(f"  {score:.3f} {item.chunk.chunk_id}")
    print("SQL hits:")
    for row in sql_hits:
        print(f"  {row['sku']}  ${row['price_usd']}  stock={row['in_stock']}")

    context = {
        "documents": [
            {"source": it.chunk.source, "text": it.chunk.text, "score": sc}
            for sc, it in doc_hits
        ],
        "products_table": sql_hits,
    }
    system = (
        "Role: support assistant.\n"
        "Use BOTH document context and the products_table JSON.\n"
        "For dishwasher safety, prefer document evidence; if not listed, say unknown.\n"
        "For price/stock, prefer the table. Cite which source you used."
    )
    user = (
        f"documents+table JSON:\n{json.dumps(context, indent=2)}\n\n"
        f"Question: {args.question}"
    )
    answer = chat(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        provider=args.provider,
    )
    print("\nHybrid answer:\n", answer)


if __name__ == "__main__":
    main()
