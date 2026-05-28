from typing import Dict, Any

from conversion_rules import (
    is_bad_runtime_command,
    is_placeholder_value,
    classify_command,
)


def validate_runtime_config(data: Dict[str, Any]) -> Dict[str, Any]:
    conn = data.get("connection", {}) or {}
    transport = conn.get("transport", "unknown")
    flags = []

    if not data.get("server"):
        return {
            "is_valid": False,
            "status": "invalid",
            "reason_code": "missing_server_name",
            "flags": ["missing_server_name"],
        }

    if transport == "stdio":
        command = conn.get("command", "")
        args = conn.get("args", []) or []
        env = conn.get("env", {}) or {}

        if not command:
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "missing_stdio_command",
                "flags": ["missing_stdio_command"],
            }

        if is_placeholder_value(command):
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "placeholder_command",
                "flags": ["placeholder_command"],
            }

        cmd_kind = classify_command(command, args)
        if cmd_kind in ["install", "build", "test", "setup"]:
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": f"bad_runtime_command_{cmd_kind}",
                "flags": [f"bad_runtime_command_{cmd_kind}"],
            }

        if is_bad_runtime_command(command, args):
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "bad_runtime_command",
                "flags": ["bad_runtime_command"],
            }

        placeholder_env_keys = []
        for key, value in env.items():
            if isinstance(value, str) and is_placeholder_value(value):
                placeholder_env_keys.append(key)

        if placeholder_env_keys:
            flags.append("missing_secret_values")
            return {
                "is_valid": False,
                "status": "needs_setup",
                "reason_code": "missing_secret_values",
                "flags": flags + placeholder_env_keys,
            }

        return {
            "is_valid": True,
            "status": "actionable",
            "reason_code": "ok",
            "flags": flags,
        }

    if transport == "http-jsonrpc":
        base_url = conn.get("base_url", "")
        if not base_url:
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "missing_base_url",
                "flags": ["missing_base_url"],
            }

        if is_placeholder_value(base_url):
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "placeholder_base_url",
                "flags": ["placeholder_base_url"],
            }

        if not (base_url.startswith("http://") or base_url.startswith("https://")):
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "invalid_base_url_scheme",
                "flags": ["invalid_base_url_scheme"],
            }

        return {
            "is_valid": True,
            "status": "actionable",
            "reason_code": "ok",
            "flags": flags,
        }

    if transport == "sse":
        sse_url = conn.get("sse_url", "")
        if not sse_url:
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "missing_sse_url",
                "flags": ["missing_sse_url"],
            }

        if is_placeholder_value(sse_url):
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "placeholder_sse_url",
                "flags": ["placeholder_sse_url"],
            }

        if not (sse_url.startswith("http://") or sse_url.startswith("https://")):
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "invalid_sse_url_scheme",
                "flags": ["invalid_sse_url_scheme"],
            }

        return {
            "is_valid": True,
            "status": "actionable",
            "reason_code": "ok",
            "flags": flags,
        }

    if transport == "websocket":
        ws_url = conn.get("ws_url", "")
        if not ws_url:
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "missing_ws_url",
                "flags": ["missing_ws_url"],
            }

        if is_placeholder_value(ws_url):
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "placeholder_ws_url",
                "flags": ["placeholder_ws_url"],
            }

        if not (ws_url.startswith("ws://") or ws_url.startswith("wss://")):
            return {
                "is_valid": False,
                "status": "invalid",
                "reason_code": "invalid_ws_url_scheme",
                "flags": ["invalid_ws_url_scheme"],
            }

        return {
            "is_valid": True,
            "status": "actionable",
            "reason_code": "ok",
            "flags": flags,
        }

    return {
        "is_valid": False,
        "status": "invalid",
        "reason_code": "unknown_transport",
        "flags": ["unknown_transport"],
    }