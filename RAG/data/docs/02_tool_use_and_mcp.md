# Tool Use and MCP (from earlier weeks)

## Tool-using agents

A tool-using agent is a loop: the model may request a tool call, your code runs the tool, you append the result, and the model continues until it produces a final answer.

Important rule: **the model never executes tools**. It only proposes calls. Your runtime validates arguments and runs the function.

## Example tools from this course

- `calculate` — safe arithmetic
- `convert_units` — length / temperature conversion
- `get_weather` — live weather via Open-Meteo
- `web_search` — lightweight data lookup

## MCP (Model Context Protocol)

MCP standardizes how a host (Cursor, Grok remote MCP, Inspector) discovers and calls tools on a server.

Week 3 built `skills-lab` MCP server with the same family of tools over stdio (local Cursor) and Streamable HTTP (remote).

## Link to RAG

RAG retrieval can itself become a tool, e.g. `search_docs(query)`. An agent can call `search_docs`, then answer with citations. That mixes Week 2 tool loops with Week 4 retrieval.
