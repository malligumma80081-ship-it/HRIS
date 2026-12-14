
import pytest

from backend.agents.tools import (
    search_report,
    search_knowledge,
    execute_tool,
    validate_query
)

SAMPLE_REPORT = """
[Page 1]
Medical Report

Hemoglobin: 12.5 g/dL
WBC Count: 7500 cells/mcL
Platelet Count: 250000 cells/mcL
"""

def test_search_report():

    result = search_report(
        SAMPLE_REPORT,
        "hemoglobin"
    )

    assert result["found"] is True

    assert any(
        "12.5" in item["line"]
        for item in result["matches"]
    )

def test_search_missing_report_value():

    result = search_report(
        SAMPLE_REPORT,
        "blood group"
    )

    assert result["found"] is False

def test_search_knowledge():

    result = search_knowledge(
        "hemoglobin"
    )

    assert result["found"] is True

    assert result["source"] == "local_knowledge_base"

def test_tool_allowlist():

    state = {
        "report_text": SAMPLE_REPORT,
        "observations": []
    }

    try:

        execute_tool(
            "execute_arbitrary_python",
            {},
            state
        )

        assert False, "Unauthorized tool executed"

    except ValueError:
        pass

def test_empty_tool_query():
    with pytest.raises(ValueError, match="Query cannot be empty"):
        search_report(SAMPLE_REPORT, "")


@pytest.mark.parametrize(
    ("query", "message"),
    [
        (None, "Query must be text"),
        (" \t\n", "Query cannot be empty"),
        ("x" * 301, "Query is too long"),
    ],
)
def test_validate_query_rejects_invalid_values(query, message):
    with pytest.raises(ValueError, match=message):
        validate_query(query)


def test_validate_query_strips_whitespace():
    assert validate_query("  hemoglobin \n") == "hemoglobin"
    assert validate_query("x" * 300) == "x" * 300


@pytest.mark.parametrize("search", [search_report, search_knowledge])
def test_search_tools_reject_invalid_queries(search):
    with pytest.raises(ValueError):
        if search is search_report:
            search(SAMPLE_REPORT, "x" * 301)
        else:
            search("x" * 301)