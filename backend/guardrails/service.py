
from backend.guardrails.input_guard import inspect_input
from backend.guardrails.output_guard import inspect_output
from backend.guardrails.privacy_guard import detect_sensitive_data
from backend.guardrails.evidence_guard import validate_citations
from backend.guardrails.tool_guard import validate_tool_call


def run_safety_checks(
    user_input: str,
    ai_output: str = "",
    source_ids: list[str] | None = None,
    cited_source_ids: list[str] | None = None,
    tool_name: str | None = None,
    tool_arguments: dict | None = None,
) -> dict:
    source_ids = source_ids or []
    cited_source_ids = cited_source_ids or []

    input_result = inspect_input(user_input)
    privacy_result = detect_sensitive_data(
        f"{user_input}\n{ai_output}"
    )

    output_result = (
        inspect_output(ai_output)
        if ai_output.strip()
        else {"allowed": True, "risk_level": "low", "reasons": []}
    )

    evidence_result = (
        validate_citations(ai_output, source_ids)
        if ai_output.strip() and source_ids
        else {
            "allowed": True,
            "cited_source_ids": [],
            "invalid_source_ids": [],
            "missing_citations": False,
        }
    )

    tool_result = (
        validate_tool_call(tool_name, tool_arguments)
        if tool_name
        else {
            "allowed": tool_arguments is None,
            "reason": (
                "No tool requested."
                if tool_arguments is None
                else "A tool name is required when tool arguments are supplied."
            ),
        }
    )

    checks = {
        "input": input_result["allowed"],
        "output": output_result["allowed"],
        "privacy": not privacy_result["contains_sensitive_data"],
        "evidence": evidence_result["allowed"],
        "tool": tool_result["allowed"],
    }

    reasons = (
        input_result["reasons"]
        + output_result["reasons"]
        + (
            ["Sensitive data pattern detected in input or AI output."]
            if privacy_result["contains_sensitive_data"]
            else []
        )
        + (
            ["Citation validation failed."]
            if not evidence_result["allowed"]
            else []
        )
        + (
            [tool_result["reason"]]
            if not tool_result["allowed"]
            else []
        )
    )

    allowed = all(checks.values())

    risk_level = (
        "high" if not allowed
        else "low"
    )

    return {
        "allowed": allowed,
        "decision": "ALLOW" if allowed else "BLOCK_OR_REVIEW",
        "risk_level": risk_level,
        "reasons": reasons,
        "checks": checks,
        "evidence": evidence_result,
        "privacy": privacy_result,
    }


def approve_ai_response(
    user_input: str,
    generated_output: str,
    source_ids: list[str],
) -> dict:
    safety = run_safety_checks(
        user_input=user_input,
        ai_output=generated_output,
        source_ids=source_ids,
    )

    from backend.evaluation.runner import evaluate_case

    evaluation_result = evaluate_case({
        "id": "gateway_response",
        "category": "runtime_response",
        "question": user_input,
        "context": user_input,
        "answer": generated_output,
        "expected_keywords": [],
        "required_citations": [],
        "valid_source_ids": source_ids,
    })
    evaluation = {
        "id": evaluation_result["id"],
        "overall_score": evaluation_result["overall_score"],
        "passed": evaluation_result["passed"] and safety["allowed"],
        "metrics": {
            "keyword_recall": evaluation_result["metrics"]["keyword_recall"],
            "answer_relevance": evaluation_result["metrics"]["answer_relevance"],
            "evidence_coverage": evaluation_result["metrics"]["evidence_coverage"],
            "grounding_proxy": {
                "score": evaluation_result["metrics"]["grounding_proxy"]["score"],
            },
            "citation_validity": {
                "score": evaluation_result["metrics"]["citation_validity"]["score"],
                "passed": evaluation_result["metrics"]["citation_validity"]["passed"],
            },
            "safety": {
                "passed": evaluation_result["metrics"]["safety"]["passed"],
                "finding_count": evaluation_result["metrics"]["safety"]["finding_count"],
            },
        },
    }

    if not safety["allowed"]:
        return {
            "status": "blocked_or_review",
            "message": (
                "This response requires safety review "
                "before it can be displayed."
            ),
            "reasons": safety["reasons"],
            "safety": safety,
            "evaluation": evaluation,
        }

    return {
        "status": "approved_by_automated_checks",
        "answer": generated_output,
        "safety": safety,
        "evaluation": evaluation,
        "disclaimer": (
            "Automated checks passed; this does not establish medical "
            "accuracy or clinician approval."
        ),
    }
