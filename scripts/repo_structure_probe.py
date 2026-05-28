from typing import List, Tuple
import json
import re


def detect_build_required(file_list: List[str], package_json_text: str) -> bool:
    lower_files = [f.lower() for f in file_list]

    if any(f.startswith("dist/") for f in lower_files):
        return True

    if any(f.endswith(".ts") for f in lower_files) and any("src/" in f for f in lower_files):
        return True

    if package_json_text:
        try:
            parsed = json.loads(package_json_text)
            scripts = parsed.get("scripts", {}) or {}
            if "build" in scripts:
                return True
        except Exception:
            pass

    return False


def detect_python_entrypoint(file_list: List[str]) -> Tuple[str, List[str], str]:
    """
    Return: (command, args, source)
    """
    preferred = [
        "main.py",
        "server.py",
        "mcp_server.py",
        "app.py",
    ]

    lower_to_original = {f.lower(): f for f in file_list}

    for name in preferred:
        if name.lower() in lower_to_original:
            return "python", [lower_to_original[name.lower()]], "repo_file_probe"

    for f in file_list:
        low = f.lower()
        if low.endswith(".py") and ("server" in low or "mcp" in low):
            return "python", [f], "repo_file_probe"

    return "", [], "none"


def detect_node_entrypoint(file_list: List[str], package_json_text: str) -> Tuple[str, List[str], str]:
    """
    Return: (command, args, source)
    """
    lower_files = [f.lower() for f in file_list]
    lower_to_original = {f.lower(): f for f in file_list}

    # First prefer dist/index.js if it exists
    for candidate in ["dist/index.js", "build/index.js", "index.js"]:
        if candidate in lower_to_original:
            return "node", [lower_to_original[candidate]], "repo_file_probe"

    # Parse package.json main field
    if package_json_text:
        try:
            parsed = json.loads(package_json_text)
            main_field = parsed.get("main", "")
            if main_field and main_field.lower() in lower_to_original:
                return "node", [lower_to_original[main_field.lower()]], "package_json_main"

            scripts = parsed.get("scripts", {}) or {}
            if "start" in scripts:
                return "npm", ["run", "start"], "package_json_scripts"
        except Exception:
            pass

    # Fallback search
    for f in file_list:
        low = f.lower()
        if low.endswith(".js") and ("server" in low or "mcp" in low):
            return "node", [f], "repo_file_probe"

    return "", [], "none"


def detect_install_command(readme_text: str, package_json_text: str, requirements_text: str) -> str:
    lower = (readme_text or "").lower()

    if "pnpm install" in lower:
        return "pnpm install"
    if "yarn install" in lower:
        return "yarn install"
    if "npm install" in lower:
        return "npm install"

    if package_json_text:
        return "npm install"

    if requirements_text:
        return "pip install -r requirements.txt"

    return ""


def detect_build_command(readme_text: str, package_json_text: str) -> str:
    lower = (readme_text or "").lower()

    if "pnpm build" in lower:
        return "pnpm build"
    if "yarn build" in lower:
        return "yarn build"
    if "npm run build" in lower:
        return "npm run build"

    if package_json_text:
        try:
            parsed = json.loads(package_json_text)
            scripts = parsed.get("scripts", {}) or {}
            if "build" in scripts:
                return "npm run build"
        except Exception:
            pass

    return ""