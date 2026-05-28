import asyncio
import csv
import json
import os
import time
from datetime import datetime
from typing import Dict, Any, List

from server_loader import load_mcp_servers_from_dir
from preflight import run_preflight
from healthcheck import mark_health
from connectors import make_connector

from executor import build_actions_for_test_case, try_visit, evaluate_benchmark_outcome
from observability.ids import generate_experiment_id, generate_attempt_id
from reports.benchmark_report_generator import generate_benchmark_reports


def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def append_result_csv(path: str, row: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    exists = os.path.exists(path)

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def append_result_jsonl(path: str, row: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def is_browser_capable(server: Dict[str, Any], cfg: Dict[str, Any]) -> bool:
    tags_text = " ".join(server.get("tags", [])).lower()
    tools_text = " ".join(server.get("tools", [])).lower()

    tag_keywords = cfg.get("browser_tag_keywords", [])
    tool_keywords = cfg.get("browser_tool_keywords", [])

    tag_hit = any(x.lower() in tags_text for x in tag_keywords)
    tool_hit = any(x.lower() in tools_text for x in tool_keywords)

    return tag_hit or tool_hit


async def run_one_benchmark(
    server: Dict[str, Any],
    test_case: Dict[str, Any],
    cfg: Dict[str, Any],
    experiment_id: str
) -> Dict[str, Any]:
    started = time.time()
    attempt_id = generate_attempt_id()

    result_row = {
        "experiment_id": experiment_id,
        "attempt_id": attempt_id,
        "timestamp": datetime.utcnow().isoformat(),
        "server": server.get("id", ""),
        "config_file": server.get("config_file", ""),
        "transport": server.get("transport", ""),
        "captcha_type": test_case.get("captcha_type", ""),
        "url": test_case.get("url", ""),
        "healthy": server.get("healthy", False),
        "preflight_ok": server.get("preflight_ok", True),
        "tool_count": len(server.get("tools", [])),
        "tools": ",".join(server.get("tools", [])),
        "solved": False,
        "verdict": "",
        "failure_reason": "",
        "raw_verdict": "",
        "duration_seconds": 0.0,
        "artifacts_dir": ""
    }

    if not server.get("healthy", False):
        result_row["verdict"] = "FAIL_SERVER_UNHEALTHY"
        result_row["failure_reason"] = server.get("health_error", "Server unhealthy")
        result_row["duration_seconds"] = round(time.time() - started, 2)
        return result_row

    try:
        async with make_connector(server, timeout=cfg.get("connector_timeout_seconds", 60)) as conn:
            tools = conn.available_tools or []
            tool_names = {
                t.get("name")
                for t in tools
                if isinstance(t, dict) and t.get("name")
            }

            result_row["tool_count"] = len(tool_names)
            result_row["tools"] = ",".join(sorted(tool_names))

            actions = build_actions_for_test_case(test_case, tool_names)
            out = await try_visit(conn, test_case["url"], actions, test_case=test_case)

            eval_result = evaluate_benchmark_outcome(out, test_case)

            result_row["solved"] = eval_result["passed"]
            result_row["raw_verdict"] = eval_result["raw_verdict"]

            if eval_result["passed"]:
                result_row["verdict"] = "PASS"
                result_row["failure_reason"] = ""
            else:
                result_row["verdict"] = "FAIL_CAPTCHA_NOT_SOLVED"
                result_row["failure_reason"] = "No success keyword or positive verdict detected"

    except Exception as e:
        result_row["verdict"] = "FAIL_TOOL_OR_EXECUTION_ERROR"
        result_row["failure_reason"] = str(e)

    result_row["duration_seconds"] = round(time.time() - started, 2)
    return result_row


async def main():
    base_dir = os.path.dirname(__file__)
    cfg = load_json(os.path.join(base_dir, "benchmark_config.json"))
    tests = load_json(os.path.join(base_dir, cfg["tests_file"]))

    servers_dir = os.path.join(base_dir, cfg["servers_dir"])
    results_csv = os.path.join(base_dir, cfg["results_csv"])
    results_jsonl = os.path.join(base_dir, cfg["results_jsonl"])
    summaries_dir = os.path.join(base_dir, cfg["benchmark_summaries_dir"])

    experiment_id = generate_experiment_id()

    servers = load_mcp_servers_from_dir(servers_dir)
    print("Loaded servers:", len(servers))

    servers = run_preflight(servers)
    servers = await mark_health(servers, timeout=cfg.get("connector_timeout_seconds", 60))

    candidate_servers = []
    for s in servers:
        if cfg.get("only_healthy_servers", True) and not s.get("healthy", False):
            continue
        if is_browser_capable(s, cfg):
            candidate_servers.append(s)

    max_servers = cfg.get("max_servers", 0)
    if max_servers and max_servers > 0:
        candidate_servers = candidate_servers[:max_servers]

    print("Benchmark candidate servers:", len(candidate_servers))
    print("Benchmark tests:", len(tests))

    for server in candidate_servers:
        for test_case in tests:
            print(f"Running server={server.get('id')} captcha={test_case.get('captcha_type')}")
            row = await run_one_benchmark(server, test_case, cfg, experiment_id)
            append_result_csv(results_csv, row)
            append_result_jsonl(results_jsonl, row)

    generate_benchmark_reports(results_csv, summaries_dir)
    print("Benchmark finished.")
    print("Results CSV:", results_csv)
    print("Summaries dir:", summaries_dir)


if __name__ == "__main__":
    asyncio.run(main())