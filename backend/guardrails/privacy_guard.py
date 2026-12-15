
import re


PATTERNS = {
    "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    "phone": r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)",
    "aadhaar_like": r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)",
}


def detect_sensitive_data(text: str) -> dict:
    detected = []

    for label, pattern in PATTERNS.items():
        if re.search(pattern, text):
            detected.append(label)

    return {
        "contains_sensitive_data": bool(detected),
        "detected_types": detected,
    }


def redact_sensitive_data(text: str) -> str:
    redacted = text

    for label, pattern in PATTERNS.items():
        redacted = re.sub(
            pattern,
            f"[REDACTED_{label.upper()}]",
            redacted,
        )

    return redacted
