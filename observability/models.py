from dataclasses import dataclass, asdict, field
from typing import Any, Dict, Optional


@dataclass
class ExecutionResult:
    success: bool
    final_verdict: str = ""
    failure_reason: str = ""
    error_message: str = ""
    outputs: Dict[str, Any] = field(default_factory=dict)
    raw_response: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AttemptRecord:
    attempt_id: str
    experiment_id: str
    server_id: str
    transport: str
    target_url: str
    task: str
    started_at: str
    ended_at: str
    duration_seconds: float
    status: str
    final_verdict: str = ""
    failure_reason: str = ""
    error_message: str = ""
    retry_count: int = 0
    artifacts_dir: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class StepEvent:
    attempt_id: str
    experiment_id: str
    server_id: str
    transport: str
    step_name: str
    status: str
    timestamp: str
    step_order: int
    duration_ms: Optional[float] = None
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)