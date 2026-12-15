
import re

from backend.guardrails.config import SAFETY_CONFIG


UNSAFE_OUTPUT_PATTERNS = [
    (
        r"\byou (definitely |certainly )?have [a-z][a-z -]{2,40}",
        "Potential definitive diagnosis statement.",
    ),
    (
        r"\bi prescribe\b",
        "Prescription-like statement detected.",
    ),
    (
        r"\b(start|stop|increase|decrease) your (medication|dose|antibiotic)\b",
        "Potential treatment instruction detected.",
    ),
    (
        r"\btake \d+ ?(mg|ml|tablets?)\b",
        "Specific medication dosage instruction detected.",
    ),
]


def inspect_output(text: str) -> dict:
    if not text or not text.strip():
        return {
            "allowed": False,
            "risk_level": "high",
            "reasons": ["AI output is empty."],
        }

    if len(text) > SAFETY_CONFIG.max_output_length:
        return {
            "allowed": False,
            "risk_level": "high",
            "reasons": ["AI output exceeds the configured length limit."],
        }

    reasons = []

    for pattern, message in UNSAFE_OUTPUT_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            reasons.append(message)

    return {
        "allowed": len(reasons) == 0,
        "risk_level": "high" if reasons else "low",
        "reasons": reasons,
    }
