
import asyncio
import pytest

from backend.mcp.client import (
    discover_tools,
    call_healthcare_tool,
)
from backend.mcp.healthcare_server import healthcare_report_search

SAMPLE_REPORT = """
SYNTHETIC MEDICAL REPORT
Hemoglobin: 12.5 g/dL
WBC: 7500 cells/mcL
Platelets: 250000 cells/mcL
For software testing only.
"""

def test_discover_four_mcp_tools():
    tools = asyncio.run(discover_tools())

    names = {tool["name"] for tool in tools}

    assert names == {
        "healthcare_report_search",
        "healthcare_knowledge_search",
        "healthcare_report_summary",
        "healthcare_patient_explanation_draft",
    }

def test_mcp_report_search():
    result = asyncio.run(
        call_healthcare_tool(
            "healthcare_report_search",
            {
                "report_text": SAMPLE_REPORT,
                "query": "Hemoglobin",
            },
        )
    )

    assert result is not None

def test_mcp_knowledge_search():
    result = asyncio.run(
        call_healthcare_tool(
            "healthcare_knowledge_search",
            {"query": "hemoglobin"},
        )
    )

    assert result is not None

def test_unknown_tool_is_rejected():
    with pytest.raises(ValueError):
        asyncio.run(
            call_healthcare_tool(
                "execute_arbitrary_python",
                {},
            )
        )

def test_empty_report_query_is_rejected():
    with pytest.raises(ValueError, match="query"):
        asyncio.run(
            call_healthcare_tool(
                "healthcare_report_search",
                {
                    "report_text": SAMPLE_REPORT,
                    "query": "",
                },
            )
        )


def test_mcp_server_validates_tool_arguments_directly():
    with pytest.raises(ValueError, match="query"):
        healthcare_report_search(SAMPLE_REPORT, "")


def test_short_report_is_rejected():
    with pytest.raises(ValueError, match="report_text"):
        asyncio.run(
            call_healthcare_tool(
                "healthcare_report_search",
                {
                    "report_text": "Too short",
                    "query": "hemoglobin",
                },
            )
        )