
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SafetyConfig:
    max_input_length: int = 8000
    max_output_length: int = 12000

    # Only these tools can be called by the healthcare agent.
    allowed_tools: tuple[str, ...] = (
        "search_report",
        "search_knowledge",
        "summarize_report",
        "draft_explanation",
        "finish",
        "healthcare_report_search",
        "healthcare_knowledge_search",
        "healthcare_report_summary",
        "healthcare_patient_explanation_draft",
    )

    # These patterns are screening signals, not a complete
    # medical-risk or prompt-injection classifier.
    block_prompt_injection: bool = True
    block_prescription_requests: bool = True
    require_evidence_for_clinical_claims: bool = True


SAFETY_CONFIG = SafetyConfig()
