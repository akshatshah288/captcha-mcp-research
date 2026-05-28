import json
import os
from typing import Any, Dict, Optional

from observability.models import StepEvent
from observability.time_utils import utc_now_iso


class EventLogger:
    def __init__(self, filepath: str):
        self.filepath = filepath
        os.makedirs(os.path.dirname(self.filepath), exist_ok=True)

    def log_event(
        self,
        run_ctx,
        step_name: str,
        status: str,
        details: Optional[Dict[str, Any]] = None,
        duration_ms: Optional[float] = None,
    ) -> None:
        run_ctx.step_counter += 1
        event = StepEvent(
            attempt_id=run_ctx.attempt_id,
            experiment_id=run_ctx.experiment_id,
            server_id=run_ctx.server_id,
            transport=run_ctx.transport,
            step_name=step_name,
            status=status,
            timestamp=utc_now_iso(),
            step_order=run_ctx.step_counter,
            duration_ms=duration_ms,
            details=details or {},
        )
        with open(self.filepath, "a", encoding="utf-8") as f:
            f.write(json.dumps(event.to_dict(), ensure_ascii=False) + "\n")

    def log_error(self, run_ctx, step_name: str, error_message: str, details: Optional[Dict[str, Any]] = None) -> None:
        payload = dict(details or {})
        payload["error_message"] = error_message
        self.log_event(run_ctx, step_name, "failed", payload)