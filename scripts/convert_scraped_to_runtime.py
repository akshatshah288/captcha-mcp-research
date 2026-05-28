# import json
# from pathlib import Path
# from typing import Any, Dict
# from scripts.conversion_rules import is_bad_runtime_command, is_placeholder_value, classify_command

# from parse_server_config import build_connection_from_server_config


# BASE_DIR = Path(__file__).resolve().parent.parent
# SCRAPED_DIR = BASE_DIR / "scraped_servers"
# CONVERTED_DIR = BASE_DIR / "converted_servers"
# FAILED_DIR = BASE_DIR / "failed_conversions"

# CONVERTED_DIR.mkdir(exist_ok=True)
# FAILED_DIR.mkdir(exist_ok=True)


# def load_json(path: Path):
#     with open(path, "r", encoding="utf-8") as f:
#         return json.load(f)


# def save_json(path: Path, data):
#     with open(path, "w", encoding="utf-8") as f:
#         json.dump(data, f, ensure_ascii=False, indent=2)


# def fill_if_missing(connection: Dict[str, Any], key: str, value: Any):
#     current = connection.get(key)

#     if current is None:
#         connection[key] = value
#         return
#     if current == "":
#         connection[key] = value
#         return
#     if current == [] and value:
#         connection[key] = value
#         return
#     if current == {} and value:
#         connection[key] = value
#         return
#     if isinstance(current, str) and current.strip().lower() == "unknown" and value not in ("", None, [], {}):
#         connection[key] = value
#         return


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


# def merge_connection(parsed_connection: dict, scraped_data: dict, scraped_tags: list[str]) -> dict:
#     connection = dict(parsed_connection) if parsed_connection else {}

#     fill_if_missing(connection, "transport", scraped_data.get("repo_detected_transport", "unknown"))

#     transport = connection.get("transport", "unknown")

#     if transport == "stdio":
#         fill_if_missing(connection, "command", scraped_data.get("repo_detected_command", ""))
#         fill_if_missing(connection, "args", scraped_data.get("repo_detected_args", []))
#         fill_if_missing(connection, "env", scraped_data.get("repo_detected_env", {}))
#         fill_if_missing(connection, "cwd", scraped_data.get("repo_detected_cwd", ""))

#         command = connection.get("command", "")
#         args = connection.get("args", []) or []
#         if not command or is_bad_runtime_command(command, args):
#             connection["transport"] = "unknown"

#     elif transport == "http-jsonrpc":
#         fill_if_missing(connection, "base_url", scraped_data.get("repo_detected_base_url", ""))

#     elif transport == "sse":
#         fill_if_missing(connection, "base_url", scraped_data.get("repo_detected_base_url", ""))
#         fill_if_missing(connection, "sse_url", scraped_data.get("repo_detected_sse_url", ""))

#     elif transport == "websocket":
#         fill_if_missing(connection, "ws_url", scraped_data.get("repo_detected_ws_url", ""))

#     connection.setdefault("auth", None)
#     connection.setdefault("cwd", "")

#     existing_tags = connection.get("tags", [])
#     merged_tags = list(dict.fromkeys((existing_tags or []) + (scraped_tags or [])))
#     connection["tags"] = merged_tags

#     connection["healthy"] = None
#     return connection


# def is_actionable_config(runtime_json: dict) -> bool:
#     conn = runtime_json.get("connection", {})
#     transport = conn.get("transport")

#     if transport == "stdio":
#         command = conn.get("command", "")
#         args = conn.get("args", []) or []
#         return bool(command) and not is_bad_runtime_command(command, args)

#     if transport == "http-jsonrpc":
#         base_url = conn.get("base_url", "")
#         return bool(base_url) and "/mcp" in base_url

#     if transport == "sse":
#         return bool(conn.get("sse_url"))

#     if transport == "websocket":
#         return bool(conn.get("ws_url"))

#     return False


# def convert_one_file(scraped_data: dict) -> dict:
#     name = scraped_data.get("name") or scraped_data.get("slug") or "unknown-server"
#     description = scraped_data.get("short_description") or scraped_data.get("overview_text") or ""
#     tags = scraped_data.get("tags") or []
#     server_config = scraped_data.get("server_config") or ""

#     parsed_connection = build_connection_from_server_config(server_config)
#     connection = merge_connection(parsed_connection, scraped_data, tags)

#     installation_method = scraped_data.get("repo_detected_installation_method", "unknown")
#     if installation_method == "unknown" and connection.get("transport") == "stdio":
#         installation_method = "local"

#     installation_instructions = (
#         scraped_data.get("repo_installation_instructions")
#         or scraped_data.get("how_to_use")
#         or "Converted from scraped MCP.so metadata."
#     )

#     runtime_json = {
#         "server": name,
#         "description": description,
#         "installation": {
#             "method": installation_method,
#             "instructions": installation_instructions,
#         },
#         "connection": connection,
#         "mcp_tools": {},
#         "source_metadata": {
#             "author": scraped_data.get("author", ""),
#             "detail_url": scraped_data.get("detail_url", ""),
#             "visit_server_url": scraped_data.get("visit_server_url", ""),
#             "relative_posted_time": scraped_data.get("relative_posted_time", ""),
#             "scraped_at": scraped_data.get("scraped_at", ""),
#             "faq": scraped_data.get("faq", []),
#             "key_features": scraped_data.get("key_features", []),
#             "use_cases": scraped_data.get("use_cases", []),
#         },
#     }

#     return runtime_json


# def main():
#     files = list(SCRAPED_DIR.glob("*.json"))
#     print(f"Found {len(files)} scraped files.")

#     for file_path in files:
#         try:
#             scraped_data = load_json(file_path)
#             runtime_json = convert_one_file(scraped_data)

#             out_path = CONVERTED_DIR / file_path.name
#             save_json(out_path, runtime_json)

#             if not is_actionable_config(runtime_json):
#                 failed_path = FAILED_DIR / file_path.name
#                 save_json(failed_path, runtime_json)
#                 print(f"Converted but still incomplete: {file_path.name}")
#             else:
#                 print(f"Converted successfully: {file_path.name}")

#         except Exception as e:
#             print(f"Failed to convert {file_path.name}: {e}")


# if __name__ == "__main__":
#     main()





import json
from pathlib import Path
from typing import Any, Dict

from parse_server_config import build_connection_from_server_config
from config_normalizer import normalize_connection
from config_validator import validate_runtime_config
from repair_hints import build_repair_hints


BASE_DIR = Path(__file__).resolve().parent.parent
SCRAPED_DIR = BASE_DIR / "scraped_servers"
CONVERTED_DIR = BASE_DIR / "converted_servers"
FAILED_DIR = BASE_DIR / "failed_conversions"

CONVERTED_DIR.mkdir(exist_ok=True)
FAILED_DIR.mkdir(exist_ok=True)


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def fill_if_missing(connection: Dict[str, Any], key: str, value: Any):
    current = connection.get(key)

    if current is None:
        connection[key] = value
        return

    if current == "":
        connection[key] = value
        return

    if current == [] and value:
        connection[key] = value
        return

    if current == {} and value:
        connection[key] = value
        return

    if isinstance(current, str) and current.strip().lower() == "unknown" and value not in ("", None, [], {}):
        connection[key] = value
        return


def merge_connection(parsed_connection: dict, scraped_data: dict, scraped_tags: list[str]) -> dict:
    """
    Merge parser output with repo-detected fields from scraped JSON.
    Keep the original transport when possible instead of changing broken stdio configs to 'unknown'.
    """
    connection = dict(parsed_connection) if parsed_connection else {}

    fill_if_missing(connection, "transport", scraped_data.get("repo_detected_transport", "unknown"))

    transport = connection.get("transport", "unknown")

    if transport == "stdio":
        # Prefer explicitly detected run command if present
        fill_if_missing(
            connection,
            "command",
            scraped_data.get("repo_detected_run_command", "") or scraped_data.get("repo_detected_command", ""),
        )
        fill_if_missing(
            connection,
            "args",
            scraped_data.get("repo_detected_run_args", []) or scraped_data.get("repo_detected_args", []),
        )
        fill_if_missing(connection, "env", scraped_data.get("repo_detected_env", {}))
        fill_if_missing(connection, "cwd", scraped_data.get("repo_detected_cwd", ""))

        command = connection.get("command", "")
        flags = connection.get("validation_flags", []) or []

        if not command:
            flags.append("missing_stdio_command_after_merge")

        connection["validation_flags"] = list(dict.fromkeys(flags))

    elif transport == "http-jsonrpc":
        fill_if_missing(connection, "base_url", scraped_data.get("repo_detected_base_url", ""))

    elif transport == "sse":
        fill_if_missing(connection, "base_url", scraped_data.get("repo_detected_base_url", ""))
        fill_if_missing(connection, "sse_url", scraped_data.get("repo_detected_sse_url", ""))

    elif transport == "websocket":
        fill_if_missing(connection, "ws_url", scraped_data.get("repo_detected_ws_url", ""))

    connection.setdefault("auth", None)
    connection.setdefault("cwd", "")

    existing_tags = connection.get("tags", [])
    merged_tags = list(dict.fromkeys((existing_tags or []) + (scraped_tags or [])))
    connection["tags"] = merged_tags

    # Health is checked later by the real healthcheck
    connection["healthy"] = None

    return connection


def convert_one_file(scraped_data: dict) -> dict:
    name = scraped_data.get("name") or scraped_data.get("slug") or "unknown-server"
    description = scraped_data.get("short_description") or scraped_data.get("overview_text") or ""
    tags = scraped_data.get("tags") or []
    server_config = scraped_data.get("server_config") or ""

    parsed_connection = build_connection_from_server_config(server_config)
    connection = merge_connection(parsed_connection, scraped_data, tags)
    connection = normalize_connection(connection)

    installation_method = scraped_data.get("repo_detected_installation_method", "unknown")
    if installation_method == "unknown" and connection.get("transport") == "stdio":
        installation_method = "local"

    installation_instructions = (
        scraped_data.get("repo_installation_instructions")
        or scraped_data.get("how_to_use")
        or "Converted from scraped MCP.so metadata."
    )

    parser_source = connection.get("parser_source", "unknown")

    runtime_json = {
        "server": name,
        "description": description,
        "installation": {
            "method": installation_method,
            "instructions": installation_instructions,
        },
        "connection": connection,
        "setup": {
            "install_command": scraped_data.get("repo_detected_install_command", ""),
            "build_command": scraped_data.get("repo_detected_build_command", ""),
            "run_command": scraped_data.get("repo_detected_run_command", ""),
        },
        "mcp_tools": {},
        "source_metadata": {
            "author": scraped_data.get("author", ""),
            "detail_url": scraped_data.get("detail_url", ""),
            "visit_server_url": scraped_data.get("visit_server_url", ""),
            "relative_posted_time": scraped_data.get("relative_posted_time", ""),
            "scraped_at": scraped_data.get("scraped_at", ""),
            "faq": scraped_data.get("faq", []),
            "key_features": scraped_data.get("key_features", []),
            "use_cases": scraped_data.get("use_cases", []),
            "repo_detected_transport": scraped_data.get("repo_detected_transport", ""),
            "repo_detected_command": scraped_data.get("repo_detected_command", ""),
            "repo_detected_args": scraped_data.get("repo_detected_args", []),
            "repo_detected_base_url": scraped_data.get("repo_detected_base_url", ""),
            "repo_detected_sse_url": scraped_data.get("repo_detected_sse_url", ""),
            "repo_detected_ws_url": scraped_data.get("repo_detected_ws_url", ""),
            "repo_detected_cwd": scraped_data.get("repo_detected_cwd", ""),
        },
        "conversion_metadata": {
            "parser_source": parser_source,
            "transport_confidence": 0.8 if connection.get("transport") != "unknown" else 0.0,
            "command_confidence": 0.8 if connection.get("command") else 0.0,
            "validation_flags": connection.get("validation_flags", []),
            "repair_hints": [],
            "actionable": False,
            "status": "invalid",
            "reason_code": "not_validated_yet",
        },
    }

    validation = validate_runtime_config(runtime_json)
    runtime_json["conversion_metadata"]["actionable"] = validation["is_valid"]
    runtime_json["conversion_metadata"]["status"] = validation["status"]
    runtime_json["conversion_metadata"]["reason_code"] = validation["reason_code"]
    runtime_json["conversion_metadata"]["validation_flags"] = list(
        dict.fromkeys(
            runtime_json["conversion_metadata"].get("validation_flags", [])
            + validation.get("flags", [])
        )
    )

    runtime_json["conversion_metadata"]["repair_hints"] = build_repair_hints(runtime_json, scraped_data)

    return runtime_json


def main():
    files = list(SCRAPED_DIR.glob("*.json"))
    print(f"Found {len(files)} scraped files.")

    for file_path in files:
        try:
            scraped_data = load_json(file_path)
            runtime_json = convert_one_file(scraped_data)

            out_path = CONVERTED_DIR / file_path.name
            save_json(out_path, runtime_json)

            status = runtime_json.get("conversion_metadata", {}).get("status", "invalid")

            if status != "actionable":
                failed_path = FAILED_DIR / file_path.name
                save_json(failed_path, runtime_json)
                print(f"Converted but not actionable ({status}): {file_path.name}")
            else:
                print(f"Converted successfully: {file_path.name}")

        except Exception as e:
            print(f"Failed to convert {file_path.name}: {e}")


if __name__ == "__main__":
    main()