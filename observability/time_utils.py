from datetime import datetime, timezone


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def duration_seconds(start_monotonic: float, end_monotonic: float) -> float:
    return round(end_monotonic - start_monotonic, 3)


def duration_ms(start_monotonic: float, end_monotonic: float) -> float:
    return round((end_monotonic - start_monotonic) * 1000.0, 3)