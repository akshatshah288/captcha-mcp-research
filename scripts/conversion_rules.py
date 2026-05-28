import re
from typing import List


PLACEHOLDER_PATTERNS = [
    "<absolute_path_to_project_root>",
    "<set-me>",
    "your_api_key_here",
    "your_gemini_api_key",
    "your_openrouter_api_key_here",
    "path/to/",
    "token.json",
    "your_google_drive_folder_id",
]

INSTALL_PATTERNS = [
    "npm install",
    "pnpm install",
    "yarn install",
    "pip install",
    "poetry install",
]

BUILD_PATTERNS = [
    "npm run build",
    "pnpm build",
    "yarn build",
    "go build",
    "cargo build",
]

TEST_PATTERNS = [
    "tests/test_",
    "pytest",
    "unittest",
    "test_connection.py",
]

ENV_SETUP_PATTERNS = [
    "python -m venv",
    "python3 -m venv",
]

BAD_RUNTIME_PATTERNS = (
    INSTALL_PATTERNS
    + BUILD_PATTERNS
    + TEST_PATTERNS
    + ENV_SETUP_PATTERNS
    + [
        "@smithery/cli install",
    ]
)


def is_placeholder_value(value: str) -> bool:
    if value is None:
        return True
    if not isinstance(value, str):
        return False

    lower = value.strip().lower()
    if not lower:
        return True

    return any(pattern.lower() in lower for pattern in PLACEHOLDER_PATTERNS)


def classify_command(command: str, args: List[str]) -> str:
    full = " ".join([command] + (args or [])).strip().lower()

    if not full:
        return "unknown"

    if any(p in full for p in INSTALL_PATTERNS):
        return "install"

    if any(p in full for p in BUILD_PATTERNS):
        return "build"

    if any(p in full for p in TEST_PATTERNS):
        return "test"

    if any(p in full for p in ENV_SETUP_PATTERNS):
        return "setup"

    run_prefixes = ["npx ", "uvx ", "python ", "python3 ", "node ", "./build/"]
    if any(full.startswith(prefix) for prefix in run_prefixes):
        return "run"

    return "unknown"


def is_bad_runtime_command(command: str, args: List[str]) -> bool:
    full = " ".join([command] + (args or [])).strip().lower()
    if not full:
        return True

    return any(pattern in full for pattern in BAD_RUNTIME_PATTERNS)