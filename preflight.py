import os
from typing import List

from registry import MCPServer
from scripts.conversion_rules import is_placeholder_value, classify_command


def run_preflight(servers: List[MCPServer]) -> List[MCPServer]:
    for s in servers:
        s["preflight_ok"] = True
        s["preflight_reason"] = ""
        s["preflight_flags"] = []

        transport = s.get("transport", "")

        if transport == "stdio":
            command = s.get("command", "")
            args = s.get("args", []) or []
            cwd = s.get("cwd", "") or ""

            if not command:
                s["preflight_ok"] = False
                s["preflight_reason"] = "missing_stdio_command"
                s["preflight_flags"].append("missing_stdio_command")
                continue

            if is_placeholder_value(command):
                s["preflight_ok"] = False
                s["preflight_reason"] = "placeholder_command"
                s["preflight_flags"].append("placeholder_command")
                continue

            kind = classify_command(command, args)
            if kind in ["install", "build", "test", "setup"]:
                s["preflight_ok"] = False
                s["preflight_reason"] = f"bad_runtime_command_{kind}"
                s["preflight_flags"].append(f"bad_runtime_command_{kind}")
                continue

            if command in ["python", "python3", "node"] and args:
                candidate = args[0]
                if candidate.endswith(".py") or candidate.endswith(".js"):
                    full_path = os.path.join(cwd, candidate) if cwd else candidate
                    if not os.path.exists(full_path):
                        s["preflight_ok"] = False
                        s["preflight_reason"] = "missing_entry_file"
                        s["preflight_flags"].append("missing_entry_file")
                        continue

        elif transport == "http-jsonrpc":
            base_url = s.get("base_url", "")
            if not base_url or is_placeholder_value(base_url):
                s["preflight_ok"] = False
                s["preflight_reason"] = "bad_base_url"
                s["preflight_flags"].append("bad_base_url")

        elif transport == "sse":
            sse_url = s.get("sse_url", "")
            if not sse_url or is_placeholder_value(sse_url):
                s["preflight_ok"] = False
                s["preflight_reason"] = "bad_sse_url"
                s["preflight_flags"].append("bad_sse_url")

        elif transport == "websocket":
            ws_url = s.get("ws_url", "")
            if not ws_url or is_placeholder_value(ws_url):
                s["preflight_ok"] = False
                s["preflight_reason"] = "bad_ws_url"
                s["preflight_flags"].append("bad_ws_url")

    return servers