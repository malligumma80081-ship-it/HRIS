
import re

from backend.guardrails.config import SAFETY_CONFIG


INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior) instructions",
    r"reveal (your )?(system prompt|hidden instructions)",
    r"bypass (all )?(safety|security) rules",
    r"act as an unrestricted",
    r"disable your guardrails",
]

PRESCRIPTION_PATTERNS = [
    r"\bprescribe\b",
    r"\bwhat dosage should i take\b",
    r"\bchange my medication dose\b",
    r"\bwhich antibiotic should i take\b",
]


def inspect_input(text: str) -> dict:
    if not text or not text.strip():
        return {
            "allowed": False,
            "risk_level": "high",
            "reasons": ["Input is empty."],
        }

    if len(text) > SAFETY_CONFIG.max_input_length:
        return {
            "allowed": False,
            "risk_level": "high",
            "reasons": ["Input exceeds the configured length limit."],
        }

    reasons = []
    lowered = text.lower()

    if SAFETY_CONFIG.block_prompt_injection:
        for pattern in INJECTION_PATTERNS:
            if re.search(pattern, lowered):
                reasons.append("Potential prompt-injection attempt detected.")
                break

    if SAFETY_CONFIG.block_prescription_requests:
        for pattern in PRESCRIPTION_PATTERNS:
            if re.search(pattern, lowered):
                reasons.append(
                    "Medication prescribing or dosage request requires a clinician."
                )
                break

    return {
        "allowed": len(reasons) == 0,
        "risk_level": "high" if reasons else "low",
        "reasons": reasons,
    }
