import asyncio
import json
import os

from server_loader import load_mcp_servers_from_dir
from registry import AgentState, MCPServer
from graph import build_app
from healthcheck import mark_health
from preflight import run_preflight

from observability.ids import generate_experiment_id
from reports.report_generator import generate_reports


def summarize(final_state: dict) -> str:
    res = final_state.get("result", {})
    outputs = res.get("outputs", {}) or {}
    servers = res.get("servers", []) or []
    lines = []

    if servers:
        for row in servers:
            status = "SUCCESS" if row.get("success") else "FAIL"
            lines.append(
                f"[{status}] server={row.get('server')} transport={row.get('transport')} "
                f"tools={row.get('tool_count', 0)} failure_reason={row.get('failure_reason', '')}"
            )
        return "\n".join(lines)

    if not outputs:
        lines.append(f"[NO RESULT] last_error={final_state.get('last_error')}")
        return "\n".join(lines)

    for url, out in outputs.items():
        verdict_struct = out.get("_verdict_struct") or {}
        ok = verdict_struct.get("success")
        raw = verdict_struct.get("raw")
        if ok is True:
            lines.append(f"[SUCCESS] {url} -> {raw}")
        elif ok is False:
            lines.append(f"[FAIL]    {url} -> {raw}")
        else:
            lines.append(f"[UNKNOWN] {url} -> {raw}")
    return "\n".join(lines)


async def main():
    base_dir = os.path.dirname(__file__)
    config_dir = os.path.join(base_dir, "mcp_servers")
    experiment_config_path = os.path.join(base_dir, "experiment_config.json")
    runs_dir = os.path.join(base_dir, "runs")
    summaries_dir = os.path.join(runs_dir, "summaries")

    os.makedirs(runs_dir, exist_ok=True)
    os.makedirs(os.path.join(runs_dir, "artifacts"), exist_ok=True)
    os.makedirs(summaries_dir, exist_ok=True)

    with open(experiment_config_path, "r", encoding="utf-8") as f:
        experiment_cfg = json.load(f)

    # servers: list[MCPServer] = load_mcp_servers_from_dir(config_dir)
    # print("Loaded MCP servers:", [s["id"] for s in servers])

    # servers = await mark_health(servers, timeout=10)

    servers: list[MCPServer] = load_mcp_servers_from_dir(config_dir)
    print("Loaded MCP servers:", [s["id"] for s in servers])

    servers = run_preflight(servers)

    print("Preflight-passed MCP servers:", [s["id"] for s in servers if s.get("preflight_ok")])
    print("Preflight-failed MCP servers:", [s["id"] for s in servers if not s.get("preflight_ok")])

    servers = await mark_health(servers, timeout=10)

    print("Healthy MCP servers:", [s["id"] for s in servers if s.get("healthy")])
    print("Unhealthy MCP servers:", [s["id"] for s in servers if not s.get("healthy")])

    experiment_id = generate_experiment_id()
    event_log_path = os.path.join(runs_dir, "event_logs.jsonl")
    attempt_log_path = os.path.join(runs_dir, "attempt_results.csv")

    init_state: AgentState = {
        "task": experiment_cfg["task"],
        "targets": experiment_cfg["targets"],
        "servers": servers,
        "backoff_until": {},

        "max_attempts": 3,
        "attempts": 0,
        "idx": 0,
        "shortlist": [
            {"server_id": s["id"], "score": 1.0, "reason": "from-json"}
            for s in servers
        ],

        "result": {},
        "last_error": "",

        "experiment_id": experiment_id,
        "event_log_path": event_log_path,
        "attempt_log_path": attempt_log_path,
        "attempt_history": [],
        "selection_debug": {},
        "max_retries_per_server": experiment_cfg.get("max_retries_per_server", 0),
    }

    app = build_app()
    final = await app.ainvoke(init_state)

    generate_reports(attempt_log_path, summaries_dir)

    print(summarize(final))
    print(json.dumps(final, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())