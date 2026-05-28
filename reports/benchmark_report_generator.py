import csv
import json
import os
from collections import defaultdict


def read_rows(csv_path: str):
    if not os.path.exists(csv_path):
        return []

    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: str, rows: list, fieldnames: list):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def generate_benchmark_reports(results_csv: str, summaries_dir: str):
    os.makedirs(summaries_dir, exist_ok=True)
    rows = read_rows(results_csv)

    total = len(rows)
    passed = sum(1 for r in rows if r.get("verdict") == "PASS")
    failed = total - passed
    success_rate = round((passed / total) * 100, 2) if total else 0.0

    summary = {
        "total_tests": total,
        "total_passes": passed,
        "total_failures": failed,
        "success_rate_percent": success_rate,
    }

    with open(os.path.join(summaries_dir, "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    by_server = defaultdict(lambda: {"total": 0, "pass": 0})
    by_captcha = defaultdict(lambda: {"total": 0, "pass": 0})
    by_failure = defaultdict(int)

    for r in rows:
        server = r.get("server", "")
        captcha = r.get("captcha_type", "")
        verdict = r.get("verdict", "")
        failure_reason = r.get("failure_reason", "")

        by_server[server]["total"] += 1
        by_captcha[captcha]["total"] += 1

        if verdict == "PASS":
            by_server[server]["pass"] += 1
            by_captcha[captcha]["pass"] += 1
        else:
            by_failure[failure_reason or verdict] += 1

    server_rows = []
    for server, data in by_server.items():
        rate = round((data["pass"] / data["total"]) * 100, 2) if data["total"] else 0.0
        server_rows.append({
            "server": server,
            "total_tests": data["total"],
            "pass": data["pass"],
            "fail": data["total"] - data["pass"],
            "success_rate_percent": rate,
        })

    captcha_rows = []
    for captcha, data in by_captcha.items():
        rate = round((data["pass"] / data["total"]) * 100, 2) if data["total"] else 0.0
        captcha_rows.append({
            "captcha_type": captcha,
            "total_tests": data["total"],
            "pass": data["pass"],
            "fail": data["total"] - data["pass"],
            "success_rate_percent": rate,
        })

    failure_rows = []
    for reason, count in by_failure.items():
        failure_rows.append({
            "failure_reason": reason,
            "count": count,
        })

    write_csv(
        os.path.join(summaries_dir, "benchmark_by_server.csv"),
        server_rows,
        ["server", "total_tests", "pass", "fail", "success_rate_percent"],
    )

    write_csv(
        os.path.join(summaries_dir, "benchmark_by_captcha.csv"),
        captcha_rows,
        ["captcha_type", "total_tests", "pass", "fail", "success_rate_percent"],
    )

    write_csv(
        os.path.join(summaries_dir, "benchmark_failure_breakdown.csv"),
        failure_rows,
        ["failure_reason", "count"],
    )