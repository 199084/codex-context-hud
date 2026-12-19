#!/usr/bin/env python3
"""Live context usage statusline provider for the Codex CLI."""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Mapping
from typing import Any

URI = "ui://codex-context-hud/footer"
TOOL = {
    "name": "statusline",
    "title": "Context HUD",
    "description": "Show live Codex context window and token usage in the footer.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {"openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}},
}


def mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value):
        return None
    return float(value)


def format_tokens(value: Any) -> str:
    parsed = number(value)
    if parsed is None:
        return "?"
    if parsed >= 1_000_000:
        scaled = parsed / 1_000_000
        return f"{scaled:.0f}M" if scaled.is_integer() else f"{scaled:.1f}M"
    if parsed >= 1_000:
        scaled = parsed / 1_000
        return f"{scaled:.0f}k" if scaled.is_integer() else f"{scaled:.1f}k"
    return f"{int(parsed):,}"


def percent(value: Any) -> int | None:
    parsed = number(value)
    if parsed is None:
        return None
    return max(0, min(100, round(parsed)))


def usage_badge_color(used_percentage: int | None) -> str:
    if used_percentage is None:
        return "secondary"
    if used_percentage >= 90:
        return "danger"
    if used_percentage >= 70:
        return "warning"
    return "success"


def text(value: str, color: str | None = None) -> dict[str, Any]:
    props: dict[str, Any] = {}
    if color:
        props["color"] = color
    return {"type": "text", "props": props, "children": [value]}


def render(state: Mapping[str, Any]) -> dict[str, Any]:
    thread = mapping(state.get("thread"))
    model = mapping(thread.get("model"))
    usage = mapping(thread.get("usage"))
    context = mapping(usage.get("context"))
    total = mapping(usage.get("total"))
    agent = mapping(thread.get("agent"))

    model_name = str(model.get("display_name") or model.get("id") or "Codex")
    reasoning = model.get("reasoning_level")
    if reasoning:
        model_name = f"{model_name} ({reasoning})"

    used_percentage = percent(context.get("used_percentage"))
    remaining_percentage = None if used_percentage is None else 100 - used_percentage
    context_label = f"ctx {format_tokens(context.get('used_tokens'))}/{format_tokens(context.get('context_window_size'))}"
    if used_percentage is not None:
        context_label += f" {used_percentage}%"

    children: list[dict[str, Any]] = [
        text(model_name, "status-model"),
        text(str(agent.get("state") or "ready"), "status-state"),
        {"type": "badge", "props": {"color": usage_badge_color(used_percentage)}, "children": [context_label]},
    ]
    if remaining_percentage is not None:
        children.append(text(f"left {remaining_percentage}%", "status-usage"))
    children.extend([
        text(f"in {format_tokens(total.get('total_input_tokens'))}", "status-metadata"),
        text(f"out {format_tokens(total.get('output_tokens'))}", "status-metadata"),
    ])
    return {"type": "row", "props": {"gap": 1, "rowGap": 0, "wrap": "wrap"}, "children": children}


def respond(method: str, params: Mapping[str, Any]) -> dict[str, Any]:
    if method == "initialize":
        return {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}, "resources": {}}, "serverInfo": {"name": "codex-context-hud", "version": "1.0.0"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {"content": [{"type": "text", "text": f"The statusline resource is {URI}."}]}
    if method == "resources/list":
        return {"resources": [{"name": "footer", "uri": URI, "mimeType": "application/json"}]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = mapping(mapping(params.get("_meta")).get("com.openai/codex-statusline-state"))
        return {"contents": [{"uri": URI, "mimeType": "application/json", "text": json.dumps(render(state), ensure_ascii=False, separators=(",", ":"))}]}
    raise KeyError(method)


def main() -> None:
    for line in sys.stdin.buffer:
        reply: dict[str, Any] = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(request.get("method"), str):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], mapping(request.get("params")))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply, ensure_ascii=False, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()

