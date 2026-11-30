# Week 3 — MCP (servers + clients)

Build **one custom MCP server (Python)**, connect it to **Cursor**, test with **MCP Inspector**, and try **Grok’s remote MCP**.

Official primers:

- [MCP site](https://modelcontextprotocol.io/)
- [Tools concept](https://modelcontextprotocol.io/docs/concepts/tools)
- [Reference servers](https://github.com/modelcontextprotocol/servers)
- [Cursor MCP](https://cursor.com/docs/context/mcp) · [Cursor CLI MCP](https://cursor.com/docs/cli/mcp)
- [Grok remote MCP tools](https://docs.x.ai/docs/guides/tools/remote-mcp-tools)

---

## Mental model (interview)

```
┌─────────────┐     MCP protocol      ┌──────────────────┐
│ Host/Client │ ◄──────────────────► │ MCP Server       │
│ Cursor/Grok │   tools / resources   │ skills_lab_mcp.py│
└─────────────┘                       └──────────────────┘
```

| Idea | Meaning |
|---|---|
| **Server** | Your process that *exposes* tools/resources |
| **Host / client** | Cursor, Inspector, or Grok — *calls* those tools |
| **stdio** | Local: host starts your Python file as a subprocess |
| **Streamable HTTP** | Remote: server listens on a URL (needed for Grok cloud) |

This is the same *tool loop idea* as Week 2 — but the tool catalog is discovered through **MCP**, not hardcoded in your agent script.

---

## Folder layout

```
MCP/
  README.md                 ← you are here
  requirements.txt
  server/skills_lab_mcp.py  ← custom Python MCP server
  cursor/mcp.json.example   ← copy into .cursor/mcp.json
  inspector/HOWTO.md        ← MCP Inspector steps
  client/smoke_stdio.py     ← tiny Python client check
  grok_remote/              ← Grok remote MCP tryout
  notes/WEEK3_NOTES.md      ← fill-in lab notes
```

---

## 0) Setup (Mac)

```bash
cd MCP
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Quick local proof (no Cursor needed):

```bash
python client/smoke_stdio.py
```

---

## 1) Custom MCP server

File: `server/skills_lab_mcp.py`

| Capability | Name |
|---|---|
| Tool | `calculate` |
| Tool | `convert_units` |
| Tool | `get_weather` |
| Tool | `lab_info` |
| Resource | `lab://overview` |

Stdio (Cursor / Inspector):

```bash
python server/skills_lab_mcp.py
```

HTTP (for tunnels / remote MCP):

```bash
python server/skills_lab_mcp.py --http --port 8765
# endpoint: http://127.0.0.1:8765/mcp
```

---

## 2) Connect to Cursor

1. Copy the example config into the **repo** (project-scoped):

```bash
mkdir -p .cursor
cp MCP/cursor/mcp.json.example .cursor/mcp.json
```

2. Restart Cursor / reload MCP (Customize → MCP), or open this repo as the workspace so `${workspaceFolder}` resolves.

3. In chat, ask something like:

> Use the skills-lab MCP `calculate` tool for `(17.5 * 4) + 9 / 3`.

4. Approve the tool call when Cursor asks.

Debug: **Output → MCP Logs**.

> Prefer the venv Python if the system Python lacks deps:
> set `"command"` to the absolute path of `MCP/.venv/bin/python`.

---

## 3) Test with MCP Inspector

Follow [`inspector/HOWTO.md`](inspector/HOWTO.md).

Short path:

```bash
mcp dev server/skills_lab_mcp.py
```

---

## 4) Try Grok remote MCP

Follow [`grok_remote/README.md`](grok_remote/README.md).

Start with the public DeepWiki server (no deploy):

```bash
# needs XAI_API_KEY in repo-root .env
python grok_remote/try_remote_mcp.py
```

Stretch: tunnel your HTTP server and pass `--server-url`.

---

## Week 3 checklist

- [ ] `pip install -r requirements.txt` in `MCP/.venv`
- [ ] `python client/smoke_stdio.py` passes
- [ ] Inspector lists tools and `calculate` works
- [ ] Cursor `.cursor/mcp.json` loads `skills-lab`
- [ ] Cursor agent successfully calls at least one tool
- [ ] Grok remote MCP Path A runs (or documented blocker if no `XAI_API_KEY`)
- [ ] Notes filled in `notes/WEEK3_NOTES.md`

---

## How this relates to Week 2

| Week 2 `working_agent.py` | Week 3 MCP |
|---|---|
| Tools registered inside your Python agent | Tools registered on an **MCP server** |
| Only your script can call them | Any MCP host (Cursor, Grok, Inspector) can |
| Great for learning the loop | Great for **reusable, shareable** tool backends |
