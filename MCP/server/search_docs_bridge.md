# Optional: wire Week 4 `search_docs` into the MCP server

Your RAG tool lives at `RAG/day06_search_docs_tool.py` as `search_docs(query, top_k)`.

To expose it on the Week 3 MCP server later:

1. From `MCP/server/skills_lab_mcp.py`, import the function (adjust `sys.path` to repo root / `RAG`).
2. Add:

```python
@mcp.tool()
def search_docs(query: str, top_k: int = 4) -> dict:
    """Search lab documents and return top matching chunks with sources."""
    from day06_search_docs_tool import search_docs as _search
    return _search(query, top_k=top_k)
```

3. Re-test with MCP Inspector / Cursor.

Keep this optional for Week 4 Day 6 — the Python tool + schema printout already proves the link.
