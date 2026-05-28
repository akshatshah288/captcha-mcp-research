from dataclasses import dataclass


@dataclass
class RunContext:
    attempt_id: str
    experiment_id: str
    server_id: str
    transport: str
    target_url: str
    task: str
    retry_count: int
    artifacts_dir: str
    step_counter: int = 0