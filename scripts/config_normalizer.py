from typing import Any, Dict


def normalize_connection(connection: Dict[str, Any]) -> Dict[str, Any]:
    connection = dict(connection or {})

    connection["transport"] = (connection.get("transport") or "unknown").strip()
    connection["auth"] = connection.get("auth", None)
    connection["tags"] = connection.get("tags") or []
    connection["healthy"] = connection.get("healthy", None)
    connection["cwd"] = connection.get("cwd") or ""

    if connection["transport"] == "stdio":
        connection["command"] = connection.get("command") or ""
        connection["args"] = connection.get("args") or []
        connection["env"] = connection.get("env") or {}

    elif connection["transport"] == "http-jsonrpc":
        connection["base_url"] = connection.get("base_url") or ""

    elif connection["transport"] == "sse":
        connection["base_url"] = connection.get("base_url") or ""
        connection["sse_url"] = connection.get("sse_url") or ""

    elif connection["transport"] == "websocket":
        connection["ws_url"] = connection.get("ws_url") or ""

    connection["validation_flags"] = connection.get("validation_flags") or []

    return connection