import json
import os
from typing import List
from registry import MCPServer
from scripts.conversion_rules import is_placeholder_value


# def is_placeholder(value: str) -> bool:
#     if not value:
#         return True
#     lower = value.lower()
#     bad = [
#         "<absolute_path_to_project_root>",
#         "<set-me>",
#         "your_api_key_here",
#         "path/to/",
#     ]
#     return any(b in lower for b in bad)


def load_mcp_servers_from_dir(dir_path: str) -> List[MCPServer]:
    servers: List[MCPServer] = []

    if not os.path.isdir(dir_path):
        raise FileNotFoundError(f"Folder not found: {dir_path}")

    for filename in os.listdir(dir_path):
        if not filename.lower().endswith(".json"):
            continue

        full_path = os.path.join(dir_path, filename)

        try:
            with open(full_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue

        server_id = data.get("server") or os.path.splitext(filename)[0]
        conn = data.get("connection") or {}
        transport = conn.get("transport") or "http-jsonrpc"

        meta = data.get("conversion_metadata", {}) or {}
        if meta.get("actionable") is False and meta.get("status") == "invalid":
            continue

        server_obj: MCPServer = {
            "id": server_id,
            "transport": transport,
            "auth": conn.get("auth", None),
            "tools": [],
            "tags": conn.get("tags", []),
            "healthy": conn.get("healthy", None),
            "config_file": filename,
            "conversion_metadata": meta,
        }

        if transport == "http-jsonrpc":
            base_url = conn.get("base_url", "")
            if not base_url or is_placeholder_value(base_url) or "/mcp" not in base_url:
                continue
            server_obj["base_url"] = base_url
            servers.append(server_obj)

        elif transport == "stdio":
            command = conn.get("command", "")
            args = conn.get("args", []) or []
            if not command or is_placeholder_value(command):
                continue

            server_obj["command"] = command
            server_obj["args"] = args
            server_obj["env"] = conn.get("env", {})
            server_obj["cwd"] = conn.get("cwd", "")
            servers.append(server_obj)

        elif transport == "sse":
            base_url = conn.get("base_url", "")
            sse_url = conn.get("sse_url", "")
            if not sse_url or is_placeholder_value(sse_url):
                continue
            server_obj["base_url"] = base_url
            server_obj["sse_url"] = sse_url
            servers.append(server_obj)

        elif transport == "websocket":
            ws_url = conn.get("ws_url", "")
            if not ws_url or is_placeholder_value(ws_url):
                continue
            server_obj["ws_url"] = ws_url
            servers.append(server_obj)

        else:
            continue

    return servers