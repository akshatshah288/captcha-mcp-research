from typing import Any, Optional


def classify_failure(
    step_name: Optional[str] = None,
    exc: Optional[Exception] = None,
    message: Optional[str] = None,
    raw_response: Optional[Any] = None,
) -> str:
    text = " ".join(
        [
            str(step_name or ""),
            str(message or ""),
            str(exc or ""),
            str(raw_response or ""),
        ]
    ).lower()

    if "timeout" in text:
        return "timeout"
    if "initialize" in text and "protocol" in text:
        return "protocol_negotiation_failure"
    if "notifications/initialized" in text:
        return "protocol_negotiation_failure"
    if "tools/list" in text:
        return "tools_list_failure"
    if "tools/call" in text:
        return "tool_call_failure"
    if "health" in text:
        return "healthcheck_failure"
    if "sse connect failed" in text:
        return "connector_open_failure"
    if "ws" in text and "connect" in text:
        return "connector_open_failure"
    if "json" in text and "parse" in text:
        return "response_parse_error"
    if "404" in text or "500" in text or "502" in text or "503" in text:
        return "connector_open_failure"
    if "verdict" in text and "not found" in text:
        return "verdict_not_found"
    if "fail" in text or "rejected" in text:
        return "verification_failed"
    return "unknown_error"