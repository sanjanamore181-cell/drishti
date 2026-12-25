import re

PATTERNS = {
    "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "PHONE": r"(?:\+91[- ]?)?[6-9]\d{9}",
    "ORDER_ID": r"ORD-\d{4,}",
    "CARD": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
}

def redact(text: str) -> str:
    if not isinstance(text, str):
        return text
    for label, pattern in PATTERNS.items():
        text = re.sub(pattern, f"[REDACTED_{label}]", text)
    return text

def redact_obj(obj):
    if isinstance(obj, dict):
        return {k: redact_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_obj(v) for v in obj]
    if isinstance(obj, str):
        return redact(obj)
    return obj
