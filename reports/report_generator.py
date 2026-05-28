import csv
import json
import os

from reports.metrics import load_attempt_rows, compute_metrics


def _write_csv(path: str, rows: list, fieldnames: list) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def generate_reports(attempt_csv_path: str, summaries_dir: str) -> None:
    os.makedirs(summaries_dir, exist_ok=True)

    rows = load_attempt_rows(attempt_csv_path)
    metrics = compute_metrics(rows)

    with open(os.path.join(summaries_dir, "summary_latest.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)

    with open(os.path.join(summaries_dir, "summary_latest.txt"), "w", encoding="utf-8") as f:
        f.write(f"Total attempts: {metrics['total_attempts']}\n")
        f.write(f"Total successes: {metrics['total_successes']}\n")
        f.write(f"Total failures: {metrics['total_failures']}\n")
        f.write(f"Success rate: {metrics['success_rate']}%\n")
        f.write(f"Average duration: {metrics['average_duration_seconds']}s\n")

    transport_rows = []
    for transport, data in metrics["by_transport"].items():
        total = data["total"]
        success = data["success"]
        rate = round((success / total) * 100, 2) if total else 0.0
        transport_rows.append({
            "transport": transport,
            "total": total,
            "success": success,
            "success_rate": rate,
        })

    _write_csv(
        os.path.join(summaries_dir, "summary_by_transport.csv"),
        transport_rows,
        ["transport", "total", "success", "success_rate"],
    )

    server_rows = []
    for server_id, data in metrics["by_server"].items():
        total = data["total"]
        success = data["success"]
        rate = round((success / total) * 100, 2) if total else 0.0
        server_rows.append({
            "server_id": server_id,
            "total": total,
            "success": success,
            "success_rate": rate,
        })

    _write_csv(
        os.path.join(summaries_dir, "summary_by_server.csv"),
        server_rows,
        ["server_id", "total", "success", "success_rate"],
    )

    failure_rows = [
        {"failure_reason": reason, "count": count}
        for reason, count in metrics["failure_breakdown"].items()
    ]

    _write_csv(
        os.path.join(summaries_dir, "failure_breakdown.csv"),
        failure_rows,
        ["failure_reason", "count"],
    )