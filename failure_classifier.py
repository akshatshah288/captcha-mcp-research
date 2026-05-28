from typing import Dict


def classify_health_error(error_text: str) -> Dict[str, str]:
    lower = (error_text or "").lower()

    if "can't open file" in lower:
        return {"code": "missing_python_script", "family": "path"}

    if "no such file or directory" in lower:
        return {"code": "missing_entry_file", "family": "path"}

    if "module not found" in lower:
        return {"code": "missing_node_module_or_entry", "family": "dependency"}

    if "no module named" in lower:
        return {"code": "missing_python_dependency", "family": "dependency"}

    if "the system cannot find the file specified" in lower:
        return {"code": "missing_executable_or_bad_path", "family": "path"}

    if "401" in lower or "403" in lower:
        return {"code": "auth_failure", "family": "auth"}

    if "timeout" in lower:
        return {"code": "timeout_or_handshake_failure", "family": "network"}

    return {"code": "unknown_failure", "family": "unknown"}