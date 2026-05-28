import csv
from collections import Counter, defaultdict
from typing import Dict, Any, List


def load_attempt_rows(csv_path: str) -> List[Dict[str, Any]]:
    rows = []
    try:
        with open(csv_path, "r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                rows.append(row)
    except FileNotFoundError:
        return []
    return rows


def compute_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(rows)
    successes = sum(1 for r in rows if r.get("status") == "success")
    failures = total - successes

    durations = []
    by_transport = defaultdict(lambda: {"total": 0, "success": 0})
    by_server = defaultdict(lambda: {"total": 0, "success": 0})
    failure_counts = Counter()

    for r in rows:
        transport = r.get("transport", "")
        server_id = r.get("server_id", "")
        status = r.get("status", "")
        failure_reason = r.get("failure_reason", "")

        by_transport[transport]["total"] += 1
        by_server[server_id]["total"] += 1

        if status == "success":
            by_transport[transport]["success"] += 1
            by_server[server_id]["success"] += 1

        if failure_reason:
            failure_counts[failure_reason] += 1

        try:
            durations.append(float(r.get("duration_seconds", 0) or 0))
        except Exception:
            pass

    avg_duration = round(sum(durations) / len(durations), 3) if durations else 0.0

    return {
        "total_attempts": total,
        "total_successes": successes,
        "total_failures": failures,
        "success_rate": round((successes / total) * 100, 2) if total else 0.0,
        "average_duration_seconds": avg_duration,
        "by_transport": dict(by_transport),
        "by_server": dict(by_server),
        "failure_breakdown": dict(failure_counts),
    }