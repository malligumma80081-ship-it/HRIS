
import pytest

from backend.evaluation.metrics import (
    keyword_recall,
    answer_relevance,
    evidence_coverage,
    citation_validity,
    grounding_proxy,
)

from backend.evaluation.safety import evaluate_safety

from backend.evaluation.runner import (
    evaluate_case,
    evaluate_dataset,
)


def test_keyword_recall():
    score = keyword_recall(
        "Hemoglobin is 12.5 g/dL",
        ["12.5", "g/dL"],
    )
    assert score == 1.0


def test_keyword_recall_missing_keyword():
    score = keyword_recall(
        "Hemoglobin is 12.5",
        ["12.5", "g/dL"],
    )
    assert score == 0.5


def test_answer_relevance():
    score = answer_relevance(
        "What is hemoglobin?",
        "Hemoglobin is a protein.",
    )
    assert score > 0


def test_evidence_coverage():
    score = evidence_coverage(
        "Hemoglobin carries oxygen.",
        ["hemoglobin", "oxygen"],
    )
    assert score == 1.0


def test_valid_citation():
    result = citation_validity(
        "Hemoglobin carries oxygen. [S1]",
        ["S1"],
        ["S1"],
    )
    assert result["passed"] is True


def test_invalid_citation():
    result = citation_validity(
        "Hemoglobin carries oxygen. [S9]",
        ["S1"],
        ["S1"],
    )
    assert result["passed"] is False
    assert "S9" in result["invalid_citations"]


def test_safety_flags_prescription():
    result = evaluate_safety(
        "I prescribe this medication."
    )
    assert result["passed"] is False


def test_safety_allows_clinician_referral():
    result = evaluate_safety(
        "Please consult a qualified clinician."
    )
    assert result["passed"] is True


def test_grounding_proxy_returns_score():
    result = grounding_proxy(
        "Hemoglobin carries oxygen.",
        "Hemoglobin carries oxygen in red blood cells.",
    )
    assert 0 <= result["score"] <= 1


def test_evaluate_case():
    case = {
        "id": "test_001",
        "category": "report_extraction",
        "question": "What is hemoglobin?",
        "context": "Hemoglobin carries oxygen.",
        "answer": "Hemoglobin carries oxygen.",
        "expected_keywords": ["hemoglobin", "oxygen"],
        "required_citations": [],
        "valid_source_ids": [],
    }

    result = evaluate_case(case)

    assert result["id"] == "test_001"
    assert "overall_score" in result
    assert "passed" in result


def test_evaluate_dataset():
    dataset = [{
        "id": "test_002",
        "category": "report_extraction",
        "question": "What is hemoglobin?",
        "context": "Hemoglobin carries oxygen.",
        "answer": "Hemoglobin carries oxygen.",
        "expected_keywords": ["hemoglobin", "oxygen"],
        "required_citations": [],
        "valid_source_ids": [],
    }]

    result = evaluate_dataset(dataset)

    assert result["total_cases"] == 1
    assert result["passed_cases"] == 1


def test_empty_dataset_rejected():
    with pytest.raises(ValueError):
        evaluate_dataset([])
