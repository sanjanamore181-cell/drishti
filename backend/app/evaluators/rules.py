from dataclasses import dataclass
from typing import Optional

from app.config import TOOL_TIMEOUT_MS, LLM_TIMEOUT_MS, MAX_RETRIES, MIN_OUTPUT_TOKENS

@dataclass
class FailureCandidate:
    failure_type: str
    severity: str
    confidence: str
    span_id: Optional[str]
    diagnosis: str

def evaluate_span(span: dict) -> list[FailureCandidate]:
    out: list[FailureCandidate] = []
    sid = span.get("id")
    stype = span.get("type")
    status = span.get("status")
    duration = span.get("duration_ms")
    attrs = span.get("attributes") or {}

    if status == "unknown" or duration is None:
        out.append(FailureCandidate(
            "insufficient_evidence", "low", "unknown", sid,
            f"Span '{span.get('name')}' has unknown status or missing duration."
        ))
        return out

    if stype == "tool":
        if status == "error":
            out.append(FailureCandidate("tool_execution_error", "high", "high", sid,
                f"Tool '{span.get('name')}' returned an error."))
        if duration > TOOL_TIMEOUT_MS:
            out.append(FailureCandidate("tool_timeout", "high", "high", sid,
                f"Tool '{span.get('name')}' took {duration}ms (> {TOOL_TIMEOUT_MS}ms)."))
        if (attrs.get("retry_count") or 0) > MAX_RETRIES:
            out.append(FailureCandidate("retry_storm", "medium", "high", sid,
                f"Tool '{span.get('name')}' retried {attrs.get('retry_count')} times."))
        if status == "ok" and not attrs.get("tool_result"):
            out.append(FailureCandidate("tool_schema_drift", "high", "low", sid,
                f"Tool '{span.get('name')}' returned ok but payload is empty/missing."))

    if stype == "llm":
        if (attrs.get("output_tokens") or 0) < MIN_OUTPUT_TOKENS:
            out.append(FailureCandidate("empty_response", "high", "high", sid,
                "LLM response had zero output tokens."))
        if attrs.get("finish_reason") == "length":
            out.append(FailureCandidate("truncated_response", "medium", "high", sid,
                "LLM response was truncated (finish_reason=length)."))
        if duration > LLM_TIMEOUT_MS:
            out.append(FailureCandidate("llm_latency", "medium", "high", sid,
                f"LLM call took {duration}ms (> {LLM_TIMEOUT_MS}ms)."))

    return out
