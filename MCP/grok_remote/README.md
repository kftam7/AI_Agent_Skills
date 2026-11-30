# Try Grok’s remote MCP support

Grok (xAI) can call **remote MCP servers** over the network. xAI connects to your server URL and injects that server’s tools into the model.

Docs: [Remote MCP Tools](https://docs.x.ai/docs/guides/tools/remote-mcp-tools)

## Important constraint

Remote MCP needs a **public HTTPS (or reachable HTTP) Streamable HTTP / SSE URL**.  
`http://127.0.0.1:8765/mcp` is **not** reachable from xAI’s cloud.

So Week 3 has two paths:

| Path | What you learn | Needs |
|---|---|---|
| **A. Public demo server** | How Grok remote MCP is configured | `XAI_API_KEY` |
| **B. Your custom server + tunnel** | Full custom MCP → Grok | `XAI_API_KEY` + ngrok/cloudflare tunnel |

## Path A — public DeepWiki MCP (start here)

No deploy required. Uses `https://mcp.deepwiki.com/mcp` from xAI’s docs.

```bash
cd MCP
source .venv/bin/activate
export XAI_API_KEY=your_key   # or put it in repo-root .env
python grok_remote/try_remote_mcp.py
```

## Path B — your `skills-lab` server + tunnel

1. Run the server in HTTP mode:

```bash
cd MCP
source .venv/bin/activate
python server/skills_lab_mcp.py --http --port 8765
# listening at http://127.0.0.1:8765/mcp
```

2. Expose it (example with ngrok):

```bash
ngrok http 8765
# copy the https URL, e.g. https://abc123.ngrok-free.app
```

3. Point Grok at it:

```bash
export GROK_MCP_URL="https://abc123.ngrok-free.app/mcp"
python grok_remote/try_remote_mcp.py --server-url "$GROK_MCP_URL" --server-label skills-lab
```

Ask something that forces a tool, e.g. “Use calculate to compute (17.5*4)+9/3”.

## Pass criteria

- [ ] Path A request returns a model response (proves remote MCP wiring)  
- [ ] (Stretch) Path B calls **your** `calculate` / `get_weather` tool  
- [ ] Notes in `notes/WEEK3_NOTES.md` on what differed vs Cursor stdio MCP  
