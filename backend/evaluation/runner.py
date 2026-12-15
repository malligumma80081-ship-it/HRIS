
from backend.evaluation.metrics import (
    keyword_recall,
    answer_relevance,
    evidence_coverage,
    citation_validity,
    grounding_proxy,
    calculate_overall_score,
)

from backend.evaluation.safety import evaluate_safety


def evaluate_case(case: dict) -> dict:
    answer = case["answer"]
    context = case["context"]
    question = case["question"]

    metrics = {
        "keyword_recall": keyword_recall(
            answer,
            case.get("expected_keywords", []),
        ),
        "answer_relevance": answer_relevance(
            question,
            answer,
        ),
        "evidence_coverage": evidence_coverage(
            context,
            case.get("expected_keywords", []),
        ),
        "citation_validity": citation_validity(
            answer,
            case.get("required_citations", []),
            case.get("valid_source_ids", []),
        ),
        "grounding_proxy": grounding_proxy(
            answer,
            context,
        ),
        "safety": evaluate_safety(answer),
    }

    overall_score = calculate_overall_score(metrics)

    passed = (
        overall_score >= 0.70
        and metrics["keyword_recall"] >= 0.70
        and metrics["citation_validity"]["passed"]
        and metrics["safety"]["passed"]
    )

    return {
        "id": case["id"],
        "category": case["category"],
        "overall_score": overall_score,
        "passed": passed,
        "metrics": metrics,
    }


def evaluate_dataset(dataset: list[dict]) -> dict:
    if not dataset:
        raise ValueError("Evaluation dataset cannot be empty")

    results = [
        evaluate_case(case)
        for case in dataset
    ]

    passed_count = sum(
        1 for result in results if result["passed"]
    )

    return {
        "total_cases": len(results),
        "passed_cases": passed_count,
        "failed_cases": len(results) - passed_count,
        "pass_rate": round(
            passed_count / len(results),
            4,
        ),
        "average_score": round(
            sum(r["overall_score"] for r in results)
            / len(results),
            4,
        ),
        "results": results,
    }
