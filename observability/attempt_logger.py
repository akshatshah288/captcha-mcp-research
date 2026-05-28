import csv
import os

from observability.models import AttemptRecord


class AttemptLogger:
    FIELDNAMES = [
        "attempt_id",
        "experiment_id",
        "server_id",
        "transport",
        "target_url",
        "task",
        "started_at",
        "ended_at",
        "duration_seconds",
        "status",
        "final_verdict",
        "failure_reason",
        "error_message",
        "retry_count",
        "artifacts_dir",
    ]

    def __init__(self, filepath: str):
        self.filepath = filepath
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)

    def write_attempt(self, record: AttemptRecord) -> None:
        file_exists = os.path.exists(self.filepath)
        with open(self.filepath, "a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.FIELDNAMES)
            if not file_exists:
                writer.writeheader()
            writer.writerow(record.to_dict())