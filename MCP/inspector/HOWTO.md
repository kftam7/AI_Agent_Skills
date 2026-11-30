# Test with MCP Inspector

The [MCP Inspector](https://github.com/modelcontextprotocol/inspector) is a browser UI that talks to your server like a real MCP client. Use it before wiring Cursor so you know tools work.

## Prerequisites

- Python 3.11+
- Node.js + `npx` on your PATH (Inspector is a Node app)
- This folder’s deps installed:

```bash
cd MCP
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Option A — one command (`mcp dev`)

From `MCP/`:

```bash
source .venv/bin/activate
# ensure `mcp` is on PATH (venv bin)
mcp dev server/skills_lab_mcp.py
```

Open the URL it prints (usually something like `http://127.0.0.1:6274`).

## Option B — Inspector UI pointing at your server

```bash
npx -y @modelcontextprotocol/inspector
```

In the UI, choose **stdio** transport and set:

| Field | Value |
|---|---|
| Command | `python3` (or absolute path to `MCP/.venv/bin/python`) |
| Args | absolute path to `MCP/server/skills_lab_mcp.py` |

## What to click

1. **Tools → List tools** — you should see `calculate`, `convert_units`, `get_weather`, `lab_info`.
2. Call `lab_info` with no args.
3. Call `calculate` with `expression = "(17.5 * 4) + 9 / 3"` → expect `result: 73`.
4. Call `convert_units` with `value=12`, `from_unit=km`, `to_unit=mi`.
5. Call `get_weather` with `location=Tokyo` (needs network).
6. **Resources** — read `lab://overview`.

## Pass criteria (Week 3)

- [ ] Tools list loads without errors  
- [ ] `calculate` returns a correct number  
- [ ] At least one network tool (`get_weather`) succeeds or returns a clear `ok: false` error JSON  
- [ ] Resource `lab://overview` is readable  

Paste screenshots or notes into `notes/WEEK3_NOTES.md`.
