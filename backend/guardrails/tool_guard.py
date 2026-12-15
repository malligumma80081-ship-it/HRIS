
from backend.guardrails.config import SAFETY_CONFIG


TOOL_ARGUMENTS = {
    "search_report": ({"query"}, set()),
    "search_knowledge": ({"query"}, set()),
    "summarize_report": (set(), set()),
    "draft_explanation": (set(), set()),
    "finish": (set(), set()),
    "healthcare_report_search": (
        {"report_text", "query"},
        set(),
    ),
    "healthcare_knowledge_search": ({"query"}, set()),
    "healthcare_report_summary": ({"report_text"}, set()),
    "healthcare_patient_explanation_draft": (
        {"report_text"},
        {"evidence"},
    ),
}


def validate_tool_call(
    tool_name: str,
    arguments: dict | None = None,
) -> dict:
    if not isinstance(tool_name, str):
        return {
            "allowed": False,
            "reason": "Tool name must be text.",
        }

    if tool_name not in SAFETY_CONFIG.allowed_tools:
        return {
            "allowed": False,
            "reason": f"Tool '{tool_name}' is not allowlisted.",
        }

    if arguments is None:
        return {
            "allowed": True,
            "reason": "Tool is allowlisted.",
        }

    if not isinstance(arguments, dict):
        return {
            "allowed": False,
            "reason": "Tool arguments must be an object.",
        }

    required, optional = TOOL_ARGUMENTS[tool_name]
    missing = required - arguments.keys()
    extra = arguments.keys() - required - optional

    if missing:
        return {
            "allowed": False,
            "reason": (
                "Missing required tool argument(s): "
                + ", ".join(sorted(missing))
                + "."
            ),
        }

    if extra:
        return {
            "allowed": False,
            "reason": (
                "Unexpected tool argument(s): "
                + ", ".join(sorted(extra))
                + "."
            ),
        }

    text_limits = {
        "query": (1, 300),
        "report_text": (20, 30000),
        "evidence": (0, 10000),
    }

    for name, value in arguments.items():
        if name not in text_limits:
            continue

        minimum, maximum = text_limits[name]
        if not isinstance(value, str):
            return {
                "allowed": False,
                "reason": f"Tool argument '{name}' must be text.",
            }
        if len(value.strip()) < minimum:
            return {
                "allowed": False,
                "reason": f"Tool argument '{name}' is too short.",
            }
        if len(value) > maximum:
            return {
                "allowed": False,
                "reason": f"Tool argument '{name}' exceeds its length limit.",
            }

    return {
        "allowed": True,
        "reason": "Tool is allowlisted.",
    }
