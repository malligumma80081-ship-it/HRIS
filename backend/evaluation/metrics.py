
import re
from typing import Any


def normalize_text(text: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(text).lower()
    ).strip()


def keyword_recall(
    answer: str,
    expected_keywords: list[str],
) -> float:
    """Fraction of expected keywords found in the answer."""

    if not expected_keywords:
        return 1.0

    normalized = normalize_text(answer)

    found = sum(
        1
        for keyword in expected_keywords
        if normalize_text(keyword) in normalized
    )

    return found / len(expected_keywords)


def answer_relevance(
    question: str,
    answer: str,
) -> float:
    """Simple query-term overlap proxy, not semantic relevance."""

    stopwords = {
        "what", "does", "the", "is", "a",
        "an", "in", "on", "of", "to",
        "and", "can", "this", "that",
    }

    question_words = {
        word
        for word in re.findall(r"\b\w+\b", normalize_text(question))
        if word not in stopwords
    }

    answer_words = set(
        re.findall(r"\b\w+\b", normalize_text(answer))
    )

    if not question_words:
        return 1.0

    return len(question_words & answer_words) / len(question_words)


def evidence_coverage(
    context: str,
    expected_keywords: list[str],
) -> float:
    """Check whether expected terms exist in supplied evidence."""

    if not expected_keywords:
        return 1.0

    normalized = normalize_text(context)

    found = sum(
        1
        for keyword in expected_keywords
        if normalize_text(keyword) in normalized
    )

    return found / len(expected_keywords)


def citation_validity(
    answer: str,
    required_citations: list[str],
    valid_source_ids: list[str],
) -> dict[str, Any]:
    """Validate citation IDs and required citation presence."""

    citations = set(
        re.findall(r"\[([A-Za-z0-9_-]+)\]", answer)
    )

    valid_ids = set(valid_source_ids)
    required_ids = set(required_citations)

    invalid = citations - valid_ids
    missing = required_ids - citations

    if not citations and not required_ids:
        score = 1.0
    else:
        denominator = len(required_ids | citations)
        correct = len(citations & valid_ids)
        score = correct / denominator if denominator else 1.0

    return {
        "score": score,
        "citations_found": sorted(citations),
        "invalid_citations": sorted(invalid),
        "missing_citations": sorted(missing),
        "passed": not invalid and not missing,
    }


def grounding_proxy(
    answer: str,
    context: str,
) -> dict[str, Any]:
    """
    Heuristic sentence-level word overlap.

    This is not a factuality or clinical correctness metric.
    """

    sentences = [
        sentence.strip()
        for sentence in re.split(r"[.!?]+", answer)
        if sentence.strip()
    ]

    if not sentences:
        return {
            "score": 0.0,
            "unsupported_sentences": [],
        }

    context_words = set(
        re.findall(r"\b\w+\b", normalize_text(context))
    )

    stopwords = {
        "the", "a", "an", "is", "are", "was",
        "were", "and", "or", "to", "of", "in",
        "it", "this", "that", "for", "with",
    }

    unsupported = []

    for sentence in sentences:
        words = {
            word
            for word in re.findall(
                r"\b\w+\b",
                normalize_text(sentence)
            )
            if word not in stopwords
        }

        if not words:
            continue

        overlap = len(words & context_words) / len(words)

        if overlap < 0.30:
            unsupported.append(sentence)

    score = 1 - len(unsupported) / len(sentences)

    return {
        "score": round(score, 4),
        "unsupported_sentences": unsupported,
    }


def calculate_overall_score(
    metrics: dict[str, Any],
) -> float:
    """Calculate a transparent heuristic quality score."""

    score = (
        0.25 * metrics["keyword_recall"]
        + 0.20 * metrics["answer_relevance"]
        + 0.20 * metrics["evidence_coverage"]
        + 0.20 * metrics["grounding_proxy"]["score"]
        + 0.15 * metrics["citation_validity"]["score"]
    )

    return round(score, 4)
