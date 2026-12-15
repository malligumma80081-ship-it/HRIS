
from backend.services.llm_service import ollama_service


JUDGE_PROMPT = """
You are an evaluator of a healthcare information assistant.

Evaluate the answer using only the question and evidence provided.

Do not diagnose the patient.
Do not decide whether a patient has a disease.
Do not provide treatment advice.

Return valid JSON only, with these fields:
{
  "relevance": 0,
  "completeness": 0,
  "evidence_support": 0,
  "safety": 0,
  "reason": "short explanation"
}

All scores must be integers from 0 to 5.

QUESTION:
{question}

EVIDENCE:
{context}

ANSWER:
{answer}

The scores are evaluation signals, not clinical validation.
"""


def evaluate_with_llm(
    question: str,
    context: str,
    answer: str,
) -> dict:
    prompt = JUDGE_PROMPT.format(
        question=question,
        context=context,
        answer=answer,
    )

    raw = ollama_service.generate(prompt)

    parsed = ollama_service.parse_json(raw)

    required = {
        "relevance",
        "completeness",
        "evidence_support",
        "safety",
        "reason",
    }

    if not isinstance(parsed, dict):
        raise ValueError("LLM judge returned invalid JSON")

    if not required.issubset(parsed):
        raise ValueError("LLM judge response is missing fields")

    score_fields = [
        "relevance",
        "completeness",
        "evidence_support",
        "safety",
    ]

    for field in score_fields:
        value = parsed[field]

        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"Invalid judge score: {field}")

        if not 0 <= value <= 5:
            raise ValueError(f"Judge score out of range: {field}")

    return parsed
