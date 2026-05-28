# import asyncio
# from typing import Dict, Any, List

# from registry import AgentState, MCPServer
# # from mcp_client import MCPConnector
# from connectors import make_connector

# INIT_TIMEOUT = 60

# # def _is_server_usable(s: MCPServer) -> bool:
# #     return bool(s.get("healthy", True)) and bool(s.get("base_url"))

# def _is_server_usable(s: MCPServer) -> bool:
#     if not s.get("healthy", True):
#         return False
#     t = s.get("transport", "http-jsonrpc")
#     if t == "http-jsonrpc":
#         return bool(s.get("base_url"))
#     if t == "stdio":
#         return bool(s.get("command"))
#     return False

# async def _run_one_server(state: AgentState, srv: MCPServer) -> Dict[str, Any]:
#     """
#     Connect to one MCP server, list tools, and return response.
#     You can later route tasks per-server based on tags/tools.
#     """
#     try:
#         # async with MCPConnector(srv["base_url"], timeout=INIT_TIMEOUT) as conn:
#         async with make_connector(srv, timeout=INIT_TIMEOUT) as conn:
#             tools = conn.available_tools or []
#             tool_names = sorted([t.get("name") for t in tools if isinstance(t, dict) and t.get("name")])

#             return {
#                 "server": srv["id"],
#                 "base_url": srv["base_url"],
#                 "tags": srv.get("tags", []),
#                 "tool_count": len(tool_names),
#                 "tools": tool_names,
#                 "error": None,
#             }

#     except Exception as e:
#         return {
#             "server": srv["id"],
#             "base_url": srv.get("base_url"),
#             "tags": srv.get("tags", []),
#             "tool_count": 0,
#             "tools": [],
#             "error": str(e),
#         }

# async def invoke_all_servers_node(state: AgentState) -> AgentState:
#     """
#     Runs all healthy servers in parallel and returns their tool lists/errors.
#     """
#     servers: List[MCPServer] = state.get("servers", [])
#     usable = [s for s in servers if _is_server_usable(s)]

#     if not usable:
#         return {"last_error": "No healthy MCP servers configured.", "result": {}}

#     results = await asyncio.gather(*[_run_one_server(state, s) for s in usable])

#     return {
#         "result": {"servers": results},
#         "last_error": ""
#     }




import asyncio
import os
import time
from typing import Dict, Any, List

from registry import AgentState, MCPServer
from connectors import make_connector

from observability.ids import generate_attempt_id
from observability.time_utils import utc_now_iso, duration_seconds
from observability.run_context import RunContext
from observability.event_logger import EventLogger
from observability.attempt_logger import AttemptLogger
from observability.artifact_manager import ArtifactManager
from observability.failure_classifier import classify_failure
from observability.models import AttemptRecord

INIT_TIMEOUT = 60


def _is_server_usable(s: MCPServer) -> bool:
    if not s.get("healthy", True):
        return False

    t = s.get("transport", "http-jsonrpc")
    if t == "http-jsonrpc":
        return bool(s.get("base_url"))
    if t == "stdio":
        return bool(s.get("command"))
    if t == "sse":
        return bool(s.get("base_url")) and bool(s.get("sse_url"))
    if t == "websocket":
        return bool(s.get("ws_url"))
    return False


async def _run_one_server(state: AgentState, srv: MCPServer, retry_count: int = 0) -> Dict[str, Any]:
    experiment_id = state.get("experiment_id", "")
    event_logger = EventLogger(state["event_log_path"])
    attempt_logger = AttemptLogger(state["attempt_log_path"])
    artifact_manager = ArtifactManager(os.path.join(os.path.dirname(__file__), "runs", "artifacts"))

    attempt_id = generate_attempt_id()
    attempt_dir = artifact_manager.create_attempt_dir(attempt_id)

    target_url = state.get("targets", [""])[0] if state.get("targets") else ""
    task = state.get("task", "")

    run_ctx = RunContext(
        attempt_id=attempt_id,
        experiment_id=experiment_id,
        server_id=srv["id"],
        transport=srv.get("transport", "http-jsonrpc"),
        target_url=target_url,
        task=task,
        retry_count=retry_count,
        artifacts_dir=attempt_dir,
    )

    started_at = utc_now_iso()
    started_monotonic = time.monotonic()

    artifact_manager.save_metadata(attempt_dir, {
        "attempt_id": attempt_id,
        "experiment_id": experiment_id,
        "server_id": srv["id"],
        "transport": srv.get("transport", "http-jsonrpc"),
        "target_url": target_url,
        "task": task,
        "retry_count": retry_count,
        "tags": srv.get("tags", []),
        "selection_debug": state.get("selection_debug", {}),
    })

    event_logger.log_event(run_ctx, "attempt_started", "started", {
        "server_id": srv["id"],
        "transport": srv.get("transport", "http-jsonrpc"),
        "retry_count": retry_count,
    })

    try:
        event_logger.log_event(run_ctx, "connector_open_started", "started")

        async with make_connector(srv, timeout=INIT_TIMEOUT) as conn:
            event_logger.log_event(run_ctx, "connector_open_finished", "passed")

            tools = conn.available_tools or []
            artifact_manager.save_json(attempt_dir, "tools_list.json", {"tools": tools})

            tool_names = sorted([
                t.get("name") for t in tools
                if isinstance(t, dict) and t.get("name")
            ])

            ended_at = utc_now_iso()
            total_seconds = duration_seconds(started_monotonic, time.monotonic())

            record = AttemptRecord(
                attempt_id=attempt_id,
                experiment_id=experiment_id,
                server_id=srv["id"],
                transport=srv.get("transport", "http-jsonrpc"),
                target_url=target_url,
                task=task,
                started_at=started_at,
                ended_at=ended_at,
                duration_seconds=total_seconds,
                status="success",
                final_verdict="connected_and_listed_tools",
                failure_reason="",
                error_message="",
                retry_count=retry_count,
                artifacts_dir=attempt_dir,
            )
            attempt_logger.write_attempt(record)

            event_logger.log_event(run_ctx, "attempt_finished", "passed", {
                "tool_count": len(tool_names),
                "tools": tool_names,
            })

            return {
                "attempt_id": attempt_id,
                "server": srv["id"],
                "transport": srv.get("transport", "http-jsonrpc"),
                "base_url": srv.get("base_url"),
                "tags": srv.get("tags", []),
                "tool_count": len(tool_names),
                "tools": tool_names,
                "success": True,
                "failure_reason": "",
                "error": None,
                "artifacts_dir": attempt_dir,
            }

    except Exception as e:
        failure_reason = classify_failure(
            step_name="connector_open",
            exc=e,
            message=str(e),
        )

        artifact_manager.save_error(attempt_dir, str(e))
        artifact_manager.save_text(attempt_dir, "failure_reason.txt", failure_reason)

        ended_at = utc_now_iso()
        total_seconds = duration_seconds(started_monotonic, time.monotonic())

        record = AttemptRecord(
            attempt_id=attempt_id,
            experiment_id=experiment_id,
            server_id=srv["id"],
            transport=srv.get("transport", "http-jsonrpc"),
            target_url=target_url,
            task=task,
            started_at=started_at,
            ended_at=ended_at,
            duration_seconds=total_seconds,
            status="failure",
            final_verdict="",
            failure_reason=failure_reason,
            error_message=str(e),
            retry_count=retry_count,
            artifacts_dir=attempt_dir,
        )
        attempt_logger.write_attempt(record)

        event_logger.log_error(run_ctx, "attempt_finished", str(e), {
            "failure_reason": failure_reason,
        })

        return {
            "attempt_id": attempt_id,
            "server": srv["id"],
            "transport": srv.get("transport", "http-jsonrpc"),
            "base_url": srv.get("base_url"),
            "tags": srv.get("tags", []),
            "tool_count": 0,
            "tools": [],
            "success": False,
            "failure_reason": failure_reason,
            "error": str(e),
            "artifacts_dir": attempt_dir,
        }


async def invoke_all_servers_node(state: AgentState) -> AgentState:
    servers: List[MCPServer] = state.get("servers", [])
    usable = [s for s in servers if _is_server_usable(s)]

    if not usable:
        return {"last_error": "No healthy MCP servers configured.", "result": {}}

    max_retries = state.get("max_retries_per_server", 0)

    all_results = []
    for srv in usable:
        server_attempts = []
        for retry_count in range(max_retries + 1):
            result = await _run_one_server(state, srv, retry_count=retry_count)
            server_attempts.append(result)
            if result.get("success"):
                break
        all_results.extend(server_attempts)

    return {
        "result": {"servers": all_results},
        "attempt_history": all_results,
        "last_error": ""
    }