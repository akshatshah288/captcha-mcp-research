import json
import os
from typing import Any, Dict


class ArtifactManager:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def create_attempt_dir(self, attempt_id: str) -> str:
        attempt_dir = os.path.join(self.base_dir, attempt_id)
        os.makedirs(attempt_dir, exist_ok=True)
        return attempt_dir

    def save_json(self, attempt_dir: str, filename: str, data: Dict[str, Any]) -> str:
        path = os.path.join(attempt_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return path

    def save_text(self, attempt_dir: str, filename: str, text: str) -> str:
        path = os.path.join(attempt_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def save_error(self, attempt_dir: str, error_message: str) -> str:
        return self.save_text(attempt_dir, "error.txt", error_message)

    def save_metadata(self, attempt_dir: str, data: Dict[str, Any]) -> str:
        return self.save_json(attempt_dir, "metadata.json", data)