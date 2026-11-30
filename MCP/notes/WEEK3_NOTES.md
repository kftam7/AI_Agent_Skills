# Week 3 notes — MCP (fill this in)

## What MCP is (my words)

- Host / client: …
- Server: …
- Tool vs resource: …

## Custom server

- Server file: `MCP/server/skills_lab_mcp.py`
- Tools I verified: …
- Resource I read: …

## Cursor connection

- Config location used: project `.cursor/mcp.json` / global `~/.cursor/mcp.json`
- What I asked Cursor to do: …
- Did Cursor call `calculate` / `get_weather`? …

## MCP Inspector

- How I launched it: `mcp dev` / `npx @modelcontextprotocol/inspector`
- Screenshot or result of `calculate`: …
- Any errors: …

## Grok remote MCP

- Path A (DeepWiki) result: …
- Path B (my server + tunnel) result: … / skipped because …
- Difference vs Cursor stdio: …

## Interview soundbite

> MCP standardizes how a host discovers and calls tools on a server. I built a Python MCP server, tested it with Inspector, connected it to Cursor over stdio, and tried Grok’s remote MCP over HTTP.

## Links I used

- https://modelcontextprotocol.io/
- https://modelcontextprotocol.io/docs/concepts/tools
- https://github.com/modelcontextprotocol/servers
- https://cursor.com/docs/context/mcp
- https://docs.x.ai/docs/guides/tools/remote-mcp-tools
