#!/usr/bin/env python3
"""
Call Grok with a remote MCP server attached (xAI Responses API).

Default uses the public DeepWiki MCP from xAI docs.
Override with --server-url to hit your tunneled skills-lab server.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
load_dotenv()


def main() -> int:
    parser = argparse.ArgumentParser(description="Grok + remote MCP smoke test")
    parser.add_argument(
        "--server-url",
        default="https://mcp.deepwiki.com/mcp",
        help="MCP Streamable HTTP endpoint",
    )
    parser.add_argument("--server-label", default="deepwiki")
    parser.add_argument(
        "--server-description",
        default="Remote MCP tools for this Week 3 lab",
    )
    parser.add_argument(
        "--prompt",
        default=(
            "Using the connected MCP tools if helpful, briefly explain what "
            "https://github.com/modelcontextprotocol/servers is about."
        ),
    )
    parser.add_argument("--model", default=os.getenv("XAI_MODEL", "grok-4.7"))
    args = parser.parse_args()

    api_key = (os.getenv("XAI_API_KEY") or "").strip().strip("'\"")
    if not api_key or api_key.startswith("your_"):
        print(
            "Missing XAI_API_KEY. Add it to the repo-root .env to try Grok remote MCP.",
            file=sys.stderr,
        )
        return 1

    client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1", timeout=180.0)

    print(f"model={args.model}")
    print(f"mcp={args.server_label} → {args.server_url}")
    print(f"prompt={args.prompt}\n")

    try:
        response = client.responses.create(
            model=args.model,
            input=[{"role": "user", "content": args.prompt}],
            tools=[
                {
                    "type": "mcp",
                    "server_url": args.server_url,
                    "server_label": args.server_label,
                    "server_description": args.server_description,
                }
            ],
        )
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        body = getattr(exc, "body", None)
        if body is not None:
            print(json.dumps(body, indent=2, default=str), file=sys.stderr)
        return 1

    text = getattr(response, "output_text", None)
    if text:
        print("output_text:\n", text)
    else:
        print(json.dumps(response.model_dump(), indent=2, default=str))

    # Helpful for notes: show any tool-ish output items if present
    output = getattr(response, "output", None) or []
    toolish = [item for item in output if getattr(item, "type", "") in ("mcp_call", "mcp_list_tools", "tool_call")]
    if toolish:
        print("\nmcp-related output items:")
        for item in toolish:
            print("-", getattr(item, "type", type(item)), getattr(item, "name", ""), getattr(item, "server_label", ""))

    return 0


if __name__ == "__main__":
    sys.exit(main())
