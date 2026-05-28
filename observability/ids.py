from datetime import datetime, timezone
from uuid import uuid4


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def generate_attempt_id() -> str:
    return f"ATTEMPT-{_stamp()}-{uuid4().hex[:6]}"


def generate_experiment_id() -> str:
    return f"EXP-{_stamp()}-{uuid4().hex[:6]}"