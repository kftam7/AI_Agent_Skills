#!/usr/bin/env python3
"""
Minimal MCP client smoke test against skills_lab_mcp.py over stdio.

Does not replace MCP Inspector — just proves list_tools + call_tool from Python.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).resolve().parents[1] / "server" / "skills_lab_mcp.py"


async def main() -> int:
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = [t.name for t in tools.tools]
            print("tools:", names)

            result = await session.call_tool(
                "calculate", {"expression": "(17.5 * 4) + 9 / 3"}
            )
            print("calculate →", result.content)

            info = await session.call_tool("lab_info", {})
            print("lab_info →", info.content)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
