import json
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import requests

from conversion_rules import classify_command
from repo_structure_probe import (
    detect_build_required,
    detect_python_entrypoint,
    detect_node_entrypoint,
    detect_install_command,
    detect_build_command,
)


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0 Safari/537.36"
    )
}
REQUEST_TIMEOUT = 20

README_CANDIDATES = [
    "README.md",
    "README.MD",
    "readme.md",
    "Readme.md",
    "README",
]


def fetch_text(url: str) -> str:
    if not url:
        return ""
    try:
        r = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
        return r.text
    except Exception:
        return ""


def parse_github_repo_url(repo_url: str) -> Optional[Dict[str, str]]:
    """
    Example:
    https://github.com/MCP-Mirror/0xtotaylor_mcp-server-skyfire
    -> {"owner": "MCP-Mirror", "repo": "0xtotaylor_mcp-server-skyfire"}
    """
    if not repo_url:
        return None

    parsed = urlparse(repo_url)
    if parsed.netloc.lower() != "github.com":
        return None

    parts = parsed.path.strip("/").split("/")
    if len(parts) < 2:
        return None

    return {"owner": parts[0], "repo": parts[1]}


def fetch_github_readme(repo_url: str) -> str:
    """
    Fetch README directly from raw.githubusercontent.com.
    This is much more reliable than scraping GitHub HTML.
    """
    repo_info = parse_github_repo_url(repo_url)
    if not repo_info:
        return ""

    owner = repo_info["owner"]
    repo = repo_info["repo"]

    branches = ["main", "master"]

    for branch in branches:
        for readme_name in README_CANDIDATES:
            raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{readme_name}"
            text = fetch_text(raw_url)
            if text:
                return text

    return ""


def fetch_package_json(repo_url: str) -> str:
    repo_info = parse_github_repo_url(repo_url)
    if not repo_info:
        return ""

    owner = repo_info["owner"]
    repo = repo_info["repo"]

    branches = ["main", "master"]
    for branch in branches:
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/package.json"
        text = fetch_text(raw_url)
        if text:
            return text

    return ""


def fetch_pyproject_toml(repo_url: str) -> str:
    repo_info = parse_github_repo_url(repo_url)
    if not repo_info:
        return ""

    owner = repo_info["owner"]
    repo = repo_info["repo"]

    branches = ["main", "master"]
    for branch in branches:
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/pyproject.toml"
        text = fetch_text(raw_url)
        if text:
            return text

    return ""


def fetch_requirements_txt(repo_url: str) -> str:
    repo_info = parse_github_repo_url(repo_url)
    if not repo_info:
        return ""

    owner = repo_info["owner"]
    repo = repo_info["repo"]

    branches = ["main", "master"]
    for branch in branches:
        raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/requirements.txt"
        text = fetch_text(raw_url)
        if text:
            return text

    return ""


def detect_installation_method(readme_text: str, package_json: str, pyproject_toml: str, requirements_txt: str) -> str:
    lower = readme_text.lower()

    if package_json or "npm install" in lower or "pnpm install" in lower or "yarn install" in lower:
        return "local"

    if pyproject_toml or requirements_txt or "pip install" in lower or "python -m" in lower or "uv pip install" in lower:
        return "local"

    if "cargo build" in lower or "cargo run" in lower:
        return "local"

    if "docker build" in lower or "docker run" in lower or "dockerfile" in lower:
        return "docker"

    return "unknown"


def extract_installation_instructions(readme_text: str) -> str:
    """
    Pull only useful setup/build/run lines from the README.
    """
    lines = [line.strip() for line in readme_text.splitlines() if line.strip()]
    selected = []

    keywords = [
        "git clone",
        "clone the repository",
        "npm install",
        "pnpm install",
        "yarn install",
        "pip install",
        "requirements.txt",
        "pyproject.toml",
        ".env",
        "api key",
        "npm run build",
        "pnpm build",
        "yarn build",
        "cargo build",
        "python",
        "node ",
        "npx ",
        "uvx ",
        "./build/",
        "mcp-server",
    ]

    for line in lines:
        lower = line.lower()
        if any(keyword in lower for keyword in keywords):
            selected.append(line)

    deduped = []
    seen = set()
    for line in selected:
        if line not in seen:
            deduped.append(line)
            seen.add(line)

    return " ".join(deduped[:15]).strip()


# def detect_transport(readme_text: str) -> str:
#     lower = readme_text.lower()

#     # Strongest checks first
#     if "runs on standard input/output" in lower or "stdio" in lower:
#         return "stdio"

#     if "websocket" in lower or "ws://" in lower or "wss://" in lower:
#         return "websocket"

#     if "server-sent events" in lower or "/sse" in lower:
#         return "sse"

#     if "json-rpc" in lower or re.search(r'https?://[^\s]+/mcp', lower):
#         return "http-jsonrpc"

#     return "unknown"

def detect_transport(readme_text: str):
    lower = (readme_text or "").lower()
    scores = {
        "stdio": 0,
        "sse": 0,
        "websocket": 0,
        "http-jsonrpc": 0,
        "unknown": 0,
    }

    if "npx " in lower or "python " in lower or "python3 " in lower or "node " in lower:
        scores["stdio"] += 2
    if "stdio" in lower:
        scores["stdio"] += 1

    if "/sse" in lower or "server-sent events" in lower:
        scores["sse"] += 2

    if "ws://" in lower or "wss://" in lower or "websocket" in lower:
        scores["websocket"] += 2

    if "http://" in lower or "https://" in lower or "/mcp" in lower or "json-rpc" in lower:
        scores["http-jsonrpc"] += 2

    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "unknown"


def extract_command_and_args(readme_text: str) -> tuple[str, List[str]]:
    """
    Try to extract the actual command users run.
    """
    lines = [line.strip() for line in readme_text.splitlines() if line.strip()]

    command_patterns = [
        r"^(npx)\s+(.+)$",
        r"^(uvx)\s+(.+)$",
        r"^(python)\s+(.+)$",
        r"^(node)\s+(.+)$",
        r"^(\./build/[^\s]+)$",
        r"^(mcp-server-[^\s]+)$",
    ]

    for line in lines:
        for pattern in command_patterns:
            match = re.match(pattern, line)
            if match:
                if len(match.groups()) == 2:
                    command = match.group(1)
                    args = match.group(2).split()
                    return command, args
                if len(match.groups()) == 1:
                    return match.group(1), []

    return "", []


# def extract_env_vars(readme_text: str) -> Dict[str, str]:
#     env_vars: Dict[str, str] = {}

#     # KEY=value style
#     matches = re.findall(r"\b([A-Z][A-Z0-9_]+)\s*=\s*([^\s]+)", readme_text)
#     for key, value in matches:
#         env_vars[key] = value

#     # Mentioned variable names without assignment
#     names = re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", readme_text)
#     for name in names:
#         if name not in env_vars and (
#             name.endswith("_KEY")
#             or name.endswith("_TOKEN")
#             or name.endswith("_SECRET")
#             or name.startswith("API_")
#             or "_API_" in name
#         ):
#             env_vars[name] = "<set-me>"

#     return env_vars

def extract_env_vars(readme_text: str):
    """
    Extract environment variable names from README-like text.
    Returns both:
    - env: placeholder-filled dict
    - env_requirements: just the env var names
    """
    env_vars = {}
    env_requirements = []

    patterns = re.findall(r'\b[A-Z][A-Z0-9_]{2,}\b', readme_text or "")
    ignore = {
        "JSON", "HTTP", "HTTPS", "README", "MCP", "API"  # keep API out as generic text noise
    }

    for key in patterns:
        if key in ignore:
            continue
        if key not in env_vars:
            env_vars[key] = "<set-me>"
            env_requirements.append(key)

    return {
        "env": env_vars,
        "env_requirements": env_requirements,
    }

def split_command_line(cmd: str):
    parts = (cmd or "").strip().split()
    if not parts:
        return "", []
    return parts[0], parts[1:]


def extract_install_build_run_commands(readme_text: str):
    lines = [line.strip("` ").strip() for line in (readme_text or "").splitlines() if line.strip()]

    install_cmd = ""
    build_cmd = ""
    run_cmd = ""

    for line in lines:
        lower = line.lower()
        parts = line.split()

        if not parts:
            continue

        cmd = parts[0]
        args = parts[1:]
        kind = classify_command(cmd, args)

        if not install_cmd and kind == "install":
            install_cmd = line
        elif not build_cmd and kind == "build":
            build_cmd = line
        elif not run_cmd and kind == "run":
            run_cmd = line

    return {
        "install_command": install_cmd,
        "build_command": build_cmd,
        "run_command_text": run_cmd,
    }


def build_virtual_file_list(package_json: str, pyproject_toml: str, requirements_txt: str, readme_text: str):
    file_list = []

    if package_json:
        file_list.append("package.json")
    if pyproject_toml:
        file_list.append("pyproject.toml")
    if requirements_txt:
        file_list.append("requirements.txt")
    if readme_text:
        file_list.append("README.md")

    lower = (readme_text or "").lower()

    # Add likely mentioned files from README text
    for candidate in [
        "dist/index.js",
        "build/index.js",
        "index.js",
        "main.py",
        "server.py",
        "mcp_server.py",
        "app.py",
    ]:
        if candidate.lower() in lower:
            file_list.append(candidate)

    return list(dict.fromkeys(file_list))


# def enrich_from_repo(repo_url: str) -> Dict[str, Any]:
#     readme_text = fetch_github_readme(repo_url)
#     package_json = fetch_package_json(repo_url)
#     pyproject_toml = fetch_pyproject_toml(repo_url)
#     requirements_txt = fetch_requirements_txt(repo_url)

#     installation_method = detect_installation_method(
#         readme_text, package_json, pyproject_toml, requirements_txt
#     )
#     installation_instructions = extract_installation_instructions(readme_text)
#     transport = detect_transport(readme_text)
#     command, args = extract_command_and_args(readme_text)
#     env_vars = extract_env_vars(readme_text)

#     return {
#         "installation_method": installation_method,
#         "installation_instructions": installation_instructions,
#         "transport": transport,
#         "command": command,
#         "args": args,
#         "env": env_vars,
#         "repo_text_found": bool(readme_text),
#         "package_json_found": bool(package_json),
#         "pyproject_found": bool(pyproject_toml),
#         "requirements_found": bool(requirements_txt),
#     }

def enrich_from_repo(repo_url: str):
    """
    Enrich repo metadata to produce stronger runtime hints.

    Returns fields like:
    - repo_detected_transport
    - repo_detected_command / args
    - repo_detected_run_command / run_args
    - repo_detected_install_command
    - repo_detected_build_command
    - repo_detected_env
    - repo_detected_env_requirements
    - repo_detected_requires_build
    """
    # These helper functions should already exist in your file.
    # If your file uses different names, keep your existing fetch logic
    # and map the returned variables accordingly.
    readme_text = fetch_github_readme(repo_url) or ""
    package_json = fetch_package_json(repo_url) or ""
    pyproject_toml = fetch_pyproject_toml(repo_url) or ""
    requirements_txt = fetch_requirements_txt(repo_url) or ""

    virtual_file_list = build_virtual_file_list(
        package_json=package_json,
        pyproject_toml=pyproject_toml,
        requirements_txt=requirements_txt,
        readme_text=readme_text,
    )

    transport = detect_transport(readme_text)

    env_info = extract_env_vars(readme_text)
    env = env_info["env"]
    env_requirements = env_info["env_requirements"]

    cmd_info = extract_install_build_run_commands(readme_text)

    install_command = cmd_info["install_command"] or detect_install_command(readme_text, package_json, requirements_txt)
    build_command = cmd_info["build_command"] or detect_build_command(readme_text, package_json)
    run_command_text = cmd_info["run_command_text"]

    node_command, node_args, node_source = detect_node_entrypoint(virtual_file_list, package_json)
    py_command, py_args, py_source = detect_python_entrypoint(virtual_file_list)

    run_command = ""
    run_args = []
    run_source = "none"

    # First prefer explicit run command from README
    if run_command_text:
        run_command, run_args = split_command_line(run_command_text)
        run_source = "readme_run_command"

    # If README did not give one, use repo structure hints
    elif node_command:
        run_command, run_args = node_command, node_args
        run_source = node_source

    elif py_command:
        run_command, run_args = py_command, py_args
        run_source = py_source

    requires_build = detect_build_required(virtual_file_list, package_json)

    # Fallback main runtime command
    command = run_command
    args = run_args

    return {
        "repo_detected_installation_method": "local" if transport == "stdio" else "remote",
        "repo_installation_instructions": readme_text[:4000] if readme_text else "No README instructions found.",
        "repo_detected_transport": transport,
        "repo_detected_command": command,
        "repo_detected_args": args,
        "repo_detected_run_command": run_command,
        "repo_detected_run_args": run_args,
        "repo_detected_run_source": run_source,
        "repo_detected_install_command": install_command,
        "repo_detected_build_command": build_command,
        "repo_detected_env": env,
        "repo_detected_env_requirements": env_requirements,
        "repo_detected_requires_build": requires_build,
        "repo_detected_has_package_json": bool(package_json),
        "repo_detected_has_pyproject_toml": bool(pyproject_toml),
        "repo_detected_has_requirements_txt": bool(requirements_txt),
        "repo_detected_has_readme": bool(readme_text),
    }