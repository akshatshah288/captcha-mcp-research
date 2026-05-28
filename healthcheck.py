from typing import List
from registry import MCPServer
from connectors import make_connector
from failure_classifier import classify_health_error


async def mark_health(servers: List[MCPServer], timeout: int = 10) -> List[MCPServer]:
    for s in servers:
        try:
            transport = s.get("transport", "")

            if s.get("preflight_ok") is False:
                raise ValueError(f"Preflight failed: {s.get('preflight_reason', 'unknown')}")

            if transport == "stdio":
                if not s.get("command"):
                    raise ValueError("Missing stdio command")

            elif transport == "http-jsonrpc":
                if not s.get("base_url"):
                    raise ValueError("Missing http-jsonrpc base_url")

            elif transport == "sse":
                if not s.get("sse_url"):
                    raise ValueError("Missing sse_url")

            elif transport == "websocket":
                if not s.get("ws_url"):
                    raise ValueError("Missing ws_url")

            else:
                raise ValueError(f"Unsupported transport: {transport}")

            async with make_connector(s, timeout=timeout) as conn:
                tools = conn.available_tools or []
                s["tools"] = tools
                s["healthy"] = True
                s["health_error"] = ""
                s["health_tool_count"] = len(tools)

        except Exception as e:
            err_text = f"{type(e).__name__}: {e}"
            classified = classify_health_error(err_text)

            s["tools"] = []
            s["healthy"] = False
            s["health_error"] = err_text
            s["health_tool_count"] = 0
            s["health_failure_code"] = classified["code"]
            s["health_failure_family"] = classified["family"]

    return servers