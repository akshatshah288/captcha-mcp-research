from typing import Dict, Any, List


def build_repair_hints(runtime_json: Dict[str, Any], scraped_data: Dict[str, Any]) -> List[str]:
    hints = []
    conn = runtime_json.get("connection", {}) or {}
    transport = conn.get("transport", "unknown")

    if transport == "stdio":
        command = conn.get("command", "")
        args = conn.get("args", []) or []
        full = " ".join([command] + args).lower()

        if "install" in full:
            hints.append("The command looks like an install command. Replace it with the real runtime start command.")
        if "test" in full or "tests/test_" in full:
            hints.append("The command points to a test file. Replace it with the actual MCP server entrypoint.")
        if not conn.get("cwd"):
            hints.append("The config has empty cwd. Set cwd to the project root if the entry file is relative.")

    env = conn.get("env", {}) or {}
    for key, value in env.items():
        if isinstance(value, str) and ("<set-me>" in value or "your_" in value.lower()):
            hints.append(f"Replace placeholder environment value for {key} with a real value.")

    if transport == "http-jsonrpc" and not conn.get("base_url"):
        hints.append("Add a valid remote base_url for the MCP endpoint.")

    if transport == "sse" and not conn.get("sse_url"):
        hints.append("Add the real SSE endpoint URL.")

    if transport == "websocket" and not conn.get("ws_url"):
        hints.append("Add the real WebSocket endpoint URL.")

    if not hints:
        hints.append("No obvious repair hint found.")

    return hints