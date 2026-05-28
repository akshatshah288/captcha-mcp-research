# import json
# import re
# from scripts.conversion_rules import is_bad_runtime_command, classify_command
# from typing import Any, Dict, Optional


# def clean_code_block(text: str) -> str:
#     if not text:
#         return ""
#     text = text.strip()
#     text = re.sub(r"^```[a-zA-Z0-9_-]*\n?", "", text)
#     text = re.sub(r"\n?```$", "", text)
#     return text.strip()


# def try_parse_json(text: str) -> Optional[Dict[str, Any]]:
#     text = clean_code_block(text)
#     try:
#         return json.loads(text)
#     except Exception:
#         return None


# # def is_bad_runtime_command(command: str, args: list[str]) -> bool:
# #     full = " ".join([command] + args).lower()
# #     bad_patterns = [
# #         "npm install",
# #         "pnpm install",
# #         "yarn install",
# #         "pip install",
# #         "python -m venv",
# #         "python3 -m venv",
# #         "tests/test_",
# #         "@smithery/cli install",
# #         "go build",
# #         "cargo build",
# #     ]
# #     return any(p in full for p in bad_patterns)


# def parse_mcpservers_block(parsed: dict) -> Optional[Dict[str, Any]]:
#     mcp_servers = parsed.get("mcpServers")
#     if not isinstance(mcp_servers, dict) or not mcp_servers:
#         return None

#     _, first_cfg = next(iter(mcp_servers.items()))
#     if not isinstance(first_cfg, dict):
#         return None

#     command = first_cfg.get("command", "")
#     args = first_cfg.get("args", []) or []
#     env = first_cfg.get("env", {}) or {}
#     cwd = first_cfg.get("cwd", "")

#     if not command or is_bad_runtime_command(command, args):
#         return None

#     return {
#         "transport": "stdio",
#         "command": command,
#         "args": args,
#         "env": env,
#         "cwd": cwd,
#         "auth": None,
#         "tags": [],
#         "healthy": None,
#     }


# def detect_transport_from_text(text: str) -> str:
#     lower = text.lower()

#     if "stdio" in lower or '"command"' in lower or "'command'" in lower:
#         return "stdio"
#     if "server-sent events" in lower or "/sse" in lower:
#         return "sse"
#     if "ws://" in lower or "wss://" in lower or "websocket" in lower:
#         return "websocket"
#     if "http://" in lower or "https://" in lower or "/mcp" in lower or "json-rpc" in lower:
#         return "http-jsonrpc"

#     return "unknown"


# def extract_urls(text: str) -> list[str]:
#     return re.findall(r'https?://[^\s"\'<>]+', text)


# def extract_ws_urls(text: str) -> list[str]:
#     return re.findall(r'wss?://[^\s"\'<>]+', text)


# def extract_command_and_args(text: str):
#     lines = [line.strip() for line in text.splitlines() if line.strip()]

#     for line in lines:
#         if line.startswith("npx "):
#             parts = line.split()
#             if not is_bad_runtime_command(parts[0], parts[1:]):
#                 return parts[0], parts[1:]
#         if line.startswith("uvx "):
#             parts = line.split()
#             return parts[0], parts[1:]
#         if line.startswith("python "):
#             parts = line.split()
#             if not is_bad_runtime_command(parts[0], parts[1:]):
#                 return parts[0], parts[1:]
#         if line.startswith("python3 "):
#             parts = line.split()
#             if not is_bad_runtime_command(parts[0], parts[1:]):
#                 return parts[0], parts[1:]
#         if line.startswith("node "):
#             parts = line.split()
#             return parts[0], parts[1:]
#         if line.startswith("./build/"):
#             return line, []

#     return "", []


# def build_connection_from_server_config(server_config: str) -> Dict[str, Any]:
#     parsed = try_parse_json(server_config)

#     if parsed and isinstance(parsed, dict):
#         mcpservers_conn = parse_mcpservers_block(parsed)
#         if mcpservers_conn:
#             return mcpservers_conn

#         if "connection" in parsed and isinstance(parsed["connection"], dict):
#             conn = parsed["connection"]
#             conn.setdefault("auth", None)
#             conn.setdefault("tags", [])
#             conn.setdefault("healthy", None)
#             conn.setdefault("cwd", "")
#             return conn

#         if "transport" in parsed:
#             parsed.setdefault("auth", None)
#             parsed.setdefault("tags", [])
#             parsed.setdefault("healthy", None)
#             parsed.setdefault("cwd", "")
#             return parsed

#     transport = detect_transport_from_text(server_config)

#     if transport == "websocket":
#         ws_urls = extract_ws_urls(server_config)
#         return {
#             "transport": "websocket",
#             "ws_url": ws_urls[0] if ws_urls else "",
#             "auth": None,
#             "tags": [],
#             "healthy": None,
#         }

#     if transport == "sse":
#         urls = extract_urls(server_config)
#         base_url = ""
#         sse_url = ""
#         for url in urls:
#             if "/sse" in url:
#                 sse_url = url
#             elif "/mcp" in url:
#                 base_url = url

#         return {
#             "transport": "sse",
#             "base_url": base_url,
#             "sse_url": sse_url,
#             "auth": None,
#             "tags": [],
#             "healthy": None,
#         }

#     if transport == "stdio":
#         command, args = extract_command_and_args(server_config)
#         return {
#             "transport": "stdio",
#             "command": command,
#             "args": args,
#             "env": {},
#             "cwd": "",
#             "auth": None,
#             "tags": [],
#             "healthy": None,
#         }

#     if transport == "http-jsonrpc":
#         urls = extract_urls(server_config)
#         base_url = ""
#         for url in urls:
#             if "/mcp" in url:
#                 base_url = url
#                 break
#         if not base_url and urls:
#             base_url = urls[0]

#         return {
#             "transport": "http-jsonrpc",
#             "base_url": base_url,
#             "auth": None,
#             "tags": [],
#             "healthy": None,
#         }

#     return {
#         "transport": "unknown",
#         "auth": None,
#         "tags": [],
#         "healthy": None,
#     }





import json
import re
from typing import Any, Dict, Optional

from conversion_rules import is_bad_runtime_command, classify_command


def clean_code_block(text: str) -> str:
    if not text:
        return ""
    text = text.strip()
    text = re.sub(r"^```[a-zA-Z0-9_-]*\n?", "", text)
    text = re.sub(r"\n?```$", "", text)
    return text.strip()


def try_parse_json(text: str) -> Optional[Dict[str, Any]]:
    text = clean_code_block(text)
    try:
        return json.loads(text)
    except Exception:
        return None


def parse_mcpservers_block(parsed: dict) -> Optional[Dict[str, Any]]:
    """
    Parse MCP Desktop / Cherry Studio style config:
    {
      "mcpServers": {
        "name": {
          "command": "...",
          "args": [...],
          "env": {...},
          "cwd": "..."
        }
      }
    }
    """
    mcp_servers = parsed.get("mcpServers")
    if not isinstance(mcp_servers, dict) or not mcp_servers:
        return None

    _, first_cfg = next(iter(mcp_servers.items()))
    if not isinstance(first_cfg, dict):
        return None

    command = first_cfg.get("command", "")
    args = first_cfg.get("args", []) or []
    env = first_cfg.get("env", {}) or {}
    cwd = first_cfg.get("cwd", "")

    if not command or is_bad_runtime_command(command, args):
        return None

    return {
        "transport": "stdio",
        "command": command,
        "args": args,
        "env": env,
        "cwd": cwd,
        "auth": None,
        "tags": [],
        "healthy": None,
        "validation_flags": [],
        "parser_source": "server_config_json_mcpServers",
    }


def detect_transport_from_text(text: str) -> str:
    """
    Use a small score-based heuristic instead of first-match logic.
    This reduces false positives where one keyword appears by accident.
    """
    lower = text.lower()
    scores = {
        "stdio": 0,
        "sse": 0,
        "websocket": 0,
        "http-jsonrpc": 0,
    }

    if "stdio" in lower or '"command"' in lower or "'command'" in lower:
        scores["stdio"] += 2
    if "npx " in lower or "python " in lower or "python3 " in lower or "uvx " in lower or "node " in lower:
        scores["stdio"] += 1

    if "server-sent events" in lower or "/sse" in lower:
        scores["sse"] += 2

    if "ws://" in lower or "wss://" in lower or "websocket" in lower:
        scores["websocket"] += 2

    if "http://" in lower or "https://" in lower or "/mcp" in lower or "json-rpc" in lower:
        scores["http-jsonrpc"] += 2

    best_transport = max(scores, key=scores.get)
    return best_transport if scores[best_transport] > 0 else "unknown"


def extract_urls(text: str) -> list[str]:
    return re.findall(r'https?://[^\s"\'<>]+', text)


def extract_ws_urls(text: str) -> list[str]:
    return re.findall(r'wss?://[^\s"\'<>]+', text)


def extract_code_blocks(text: str) -> list[str]:
    """
    Extract fenced code blocks like:
    ```bash
    npx something
    ```
    """
    return re.findall(r"```(?:bash|sh|json|yaml|yml|shell)?\n(.*?)```", text, flags=re.DOTALL)


def extract_shell_lines(text: str) -> list[str]:
    blocks = extract_code_blocks(text)
    lines = []
    for block in blocks:
        lines.extend([line.strip("` ").strip() for line in block.splitlines() if line.strip()])
    return lines


def classify_candidate_line(line: str):
    parts = line.strip().split()
    if not parts:
        return "", [], "unknown"

    command = parts[0]
    args = parts[1:]
    kind = classify_command(command, args)
    return command, args, kind


def extract_command_and_args(text: str):
    """
    Prefer commands found in fenced code blocks first, then fallback to raw lines.
    Prefer commands classified as "run".
    """
    candidate_lines = []

    # First check fenced shell/code blocks
    candidate_lines.extend(extract_shell_lines(text))

    # Then fallback to all lines in the text
    candidate_lines.extend([line.strip("` ").strip() for line in text.splitlines() if line.strip()])

    best_unknown = ("", [])

    for line in candidate_lines:
        command, args, kind = classify_candidate_line(line)

        if not command:
            continue

        # Best case: looks like a real run command and is not obviously bad
        if kind == "run" and not is_bad_runtime_command(command, args):
            return command, args

        # Keep one fallback candidate only if we don't find a strong run command
        if kind == "unknown" and not best_unknown[0]:
            best_unknown = (command, args)

    return best_unknown


def build_connection_from_server_config(server_config: str) -> Dict[str, Any]:
    parsed = try_parse_json(server_config)

    if parsed and isinstance(parsed, dict):
        # First try MCP Desktop / Cherry Studio style
        mcpservers_conn = parse_mcpservers_block(parsed)
        if mcpservers_conn:
            return mcpservers_conn

        # Exact workflow-ready shape
        if "connection" in parsed and isinstance(parsed["connection"], dict):
            conn = parsed["connection"]
            conn.setdefault("auth", None)
            conn.setdefault("tags", [])
            conn.setdefault("healthy", None)
            conn.setdefault("cwd", "")
            conn.setdefault("validation_flags", [])
            conn["parser_source"] = "server_config_json_connection"
            return conn

        # Direct transport object
        if "transport" in parsed:
            parsed.setdefault("auth", None)
            parsed.setdefault("tags", [])
            parsed.setdefault("healthy", None)
            parsed.setdefault("cwd", "")
            parsed.setdefault("validation_flags", [])
            parsed["parser_source"] = "server_config_json_transport"
            return parsed

    # Fallback: text heuristics
    transport = detect_transport_from_text(server_config)

    if transport == "websocket":
        ws_urls = extract_ws_urls(server_config)
        return {
            "transport": "websocket",
            "ws_url": ws_urls[0] if ws_urls else "",
            "auth": None,
            "tags": [],
            "healthy": None,
            "validation_flags": [],
            "parser_source": "server_config_text",
        }

    if transport == "sse":
        urls = extract_urls(server_config)
        base_url = ""
        sse_url = ""

        for url in urls:
            if "/sse" in url:
                sse_url = url
            elif "/mcp" in url:
                base_url = url

        return {
            "transport": "sse",
            "base_url": base_url,
            "sse_url": sse_url,
            "auth": None,
            "tags": [],
            "healthy": None,
            "validation_flags": [],
            "parser_source": "server_config_text",
        }

    if transport == "stdio":
        command, args = extract_command_and_args(server_config)
        return {
            "transport": "stdio",
            "command": command,
            "args": args,
            "env": {},
            "cwd": "",
            "auth": None,
            "tags": [],
            "healthy": None,
            "validation_flags": [],
            "parser_source": "server_config_text",
        }

    if transport == "http-jsonrpc":
        urls = extract_urls(server_config)
        base_url = ""
        for url in urls:
            if "/mcp" in url:
                base_url = url
                break

        if not base_url and urls:
            base_url = urls[0]

        return {
            "transport": "http-jsonrpc",
            "base_url": base_url,
            "auth": None,
            "tags": [],
            "healthy": None,
            "validation_flags": [],
            "parser_source": "server_config_text",
        }

    return {
        "transport": "unknown",
        "auth": None,
        "tags": [],
        "healthy": None,
        "cwd": "",
        "validation_flags": [],
        "parser_source": "unknown",
    }