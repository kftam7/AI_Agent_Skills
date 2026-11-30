#!/usr/bin/env python3
"""
Week 3 — custom MCP server for the AI Agent Skills lab.

Exposes tools (and one resource) that any MCP host can call:
  Cursor (stdio), MCP Inspector, or a remote HTTP client (e.g. Grok remote MCP
  once the server is publicly reachable).

Run (stdio — default, for Cursor / Inspector):
  python skills_lab_mcp.py
  # or: mcp run skills_lab_mcp.py

Run (HTTP — for remote clients / tunneling):
  python skills_lab_mcp.py --http --port 8765
"""

from __future__ import annotations

import argparse
import ast
import json
import operator
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

from mcp.server import MCPServer

mcp = MCPServer(
    "skills-lab",
    # Helps hosts (and you) remember what this server is for
)

UA = "AI-Agent-Skills-MCP/1.0"


# ---------- shared helpers (same spirit as tool_using_agent/tools.py) ----------

_BIN_OPS: dict[type, Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

_LENGTH_TO_M = {
    "m": 1.0,
    "km": 1000.0,
    "cm": 0.01,
    "mm": 0.001,
    "mi": 1609.344,
    "ft": 0.3048,
    "in": 0.0254,
}


def _eval_arith(expr: str) -> float | int:
    tree = ast.parse(expr.strip(), mode="eval")

    def ev(node: ast.AST) -> float | int:
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](ev(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            return _BIN_OPS[type(node.op)](ev(node.left), ev(node.right))
        raise ValueError("Only basic arithmetic is allowed")

    return ev(tree)


def _http_json(url: str) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------- MCP tools ----------

@mcp.tool()
def calculate(expression: str) -> dict[str, Any]:
    """Safely evaluate a basic arithmetic expression (+ - * / // % ** and parentheses)."""
    try:
        value = _eval_arith(expression)
        return {"ok": True, "expression": expression, "result": value}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "expression": expression, "error": str(exc)}


@mcp.tool()
def convert_units(value: float, from_unit: str, to_unit: str) -> dict[str, Any]:
    """Convert length (m/km/cm/mm/mi/ft/in) or temperature (C/F/K)."""
    src = from_unit.strip().lower().replace("°", "")
    dst = to_unit.strip().lower().replace("°", "")
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return {"ok": False, "error": f"value must be a number, got {value!r}"}

    temp = {"c", "celsius", "f", "fahrenheit", "k", "kelvin"}
    try:
        if src in temp or dst in temp:
            if src not in temp or dst not in temp:
                return {"ok": False, "error": "both units must be temperature units"}

            def to_c(u: str, v: float) -> float:
                if u in ("c", "celsius"):
                    return v
                if u in ("f", "fahrenheit"):
                    return (v - 32) * 5 / 9
                return v - 273.15

            def from_c(u: str, c: float) -> float:
                if u in ("c", "celsius"):
                    return c
                if u in ("f", "fahrenheit"):
                    return c * 9 / 5 + 32
                return c + 273.15

            out = from_c(dst, to_c(src, amount))
            return {"ok": True, "value": amount, "from_unit": src, "to_unit": dst, "result": out}

        if src in _LENGTH_TO_M and dst in _LENGTH_TO_M:
            meters = amount * _LENGTH_TO_M[src]
            out = meters / _LENGTH_TO_M[dst]
            return {"ok": True, "value": amount, "from_unit": src, "to_unit": dst, "result": out}

        return {"ok": False, "error": f"unsupported units {from_unit!r} → {to_unit!r}"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


@mcp.tool()
def get_weather(location: str) -> dict[str, Any]:
    """Get current weather for a city using Open-Meteo (no API key required)."""
    place = location.strip()
    if not place:
        return {"ok": False, "error": "location is required"}
    try:
        geo = _http_json(
            "https://geocoding-api.open-meteo.com/v1/search?"
            + urllib.parse.urlencode({"name": place, "count": 1, "language": "en", "format": "json"})
        )
        results = geo.get("results") or []
        if not results:
            return {"ok": False, "error": f"location not found: {place}"}
        hit = results[0]
        lat, lon = hit["latitude"], hit["longitude"]
        label = ", ".join(str(hit[k]) for k in ("name", "admin1", "country") if hit.get(k))
        wx = _http_json(
            "https://api.open-meteo.com/v1/forecast?"
            + urllib.parse.urlencode(
                {
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                    "timezone": "auto",
                }
            )
        )
        current = wx.get("current") or {}
        return {
            "ok": True,
            "location": label,
            "temperature_c": current.get("temperature_2m"),
            "humidity_percent": current.get("relative_humidity_2m"),
            "wind_speed": current.get("wind_speed_10m"),
            "observed_at": current.get("time"),
            "source": "open-meteo",
        }
    except urllib.error.URLError as exc:
        return {"ok": False, "error": f"network error: {exc.reason}"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


@mcp.tool()
def lab_info() -> dict[str, Any]:
    """Return what this MCP server exposes (useful as a first Inspector / Cursor check)."""
    return {
        "server": "skills-lab",
        "week": 3,
        "tools": ["calculate", "convert_units", "get_weather", "lab_info"],
        "resources": ["lab://overview"],
        "transports": ["stdio", "streamable-http"],
    }


# ---------- MCP resource ----------

@mcp.resource("lab://overview")
def lab_overview() -> str:
    """Short overview of the Week 3 MCP lab."""
    return (
        "AI Agent Skills — Week 3 MCP lab\n"
        "This server teaches the difference between:\n"
        "  • tools  = actions the model can call\n"
        "  • resources = readable context/data\n"
        "Connect via Cursor (stdio), MCP Inspector, or HTTP for remote MCP (e.g. Grok).\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="skills-lab MCP server")
    parser.add_argument(
        "--http",
        action="store_true",
        help="Serve Streamable HTTP instead of stdio (for remote MCP / tunnels)",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    if args.http:
        # Clients connect to http://<host>:<port>/mcp
        mcp.run(transport="streamable-http", host=args.host, port=args.port)
    else:
        mcp.run()  # stdio


if __name__ == "__main__":
    main()
