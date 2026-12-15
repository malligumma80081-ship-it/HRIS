
from pathlib import Path
import json
import re

from backend.services.llm_service import ollama_service
from backend.schemas import SummaryResponse
from backend.guardrails.service import (
    approve_ai_response,
    run_safety_checks,
)

BASE_DIR = Path(__file__).resolve().parents[2]

KNOWLEDGE_DIR = BASE_DIR / "knowledge_base"


def validate_query(query: str) -> str:
    if not isinstance(query, str):
        raise ValueError("Query must be text")

    query = query.strip()
    if not query:
        raise ValueError("Query cannot be empty")
    if len(query) > 300:
        raise ValueError("Query is too long")

    return query


def search_report(
    report_text: str,
    query: str
) -> dict:
    query = validate_query(query)

    terms = [
        term.lower()
        for term in re.findall(r"[a-zA-Z0-9.]+", query)
        if len(term) > 1
    ]

    lines = report_text.splitlines()

    matches = []

    for index, line in enumerate(lines):

        if any(
            term in line.lower()
            for term in terms
        ):

            matches.append({
                "line": line.strip(),
                "page_context": (
                    lines[max(0, index - 3):index + 2]
                )
            })

    return {
        "source": "uploaded_report",
        "query": query,
        "matches": matches[:15],
        "found": bool(matches)
    }

def search_knowledge(query: str) -> dict:
    query = validate_query(query)

    results = []

    for file_path in KNOWLEDGE_DIR.glob("*.txt"):

        content = file_path.read_text(
            encoding="utf-8"
        )

        if query.lower() in content.lower():

            results.append({
                "filename": file_path.name,
                "content": content[:5000]
            })

    if not results:

        terms = query.lower().split()

        for file_path in KNOWLEDGE_DIR.glob("*.txt"):

            content = file_path.read_text(
                encoding="utf-8"
            )

            if any(
                term in content.lower()
                for term in terms
            ):

                results.append({
                    "filename": file_path.name,
                    "content": content[:5000]
                })

    return {
        "source": "local_knowledge_base",
        "results": results[:5],
        "found": bool(results)
    }

def summarize_report(report_text: str) -> dict:
    result = SummaryResponse.model_validate(
        ollama_service.summarize(report_text)
    ).model_dump()
    approval = approve_ai_response(
        user_input="Summarize the supplied medical report.",
        generated_output=json.dumps(result),
        source_ids=[],
    )

    if approval["status"] == "blocked_or_review":
        return approval

    return {
        "summary": result,
        "status": approval["status"],
        "safety": approval["safety"],
        "evaluation": approval["evaluation"],
        "disclaimer": approval["disclaimer"],
    }

def draft_explanation(
    report_text: str,
    observations: list
) -> dict:

    evidence = [
        item for item in observations
        if item.get("tool") in [
            "search_report",
            "search_knowledge",
            "summarize_report"
        ]
    ]

    prompt = f"""
Create a patient-friendly explanation draft.

Use the uploaded report as the source for
patient-specific values.

Use local educational references only to explain
medical terminology.

Never diagnose or prescribe.

Do not invent findings.

If evidence is missing, explicitly state that.

UPLOADED REPORT:
{report_text[:12000]}

PREVIOUS TOOL OBSERVATIONS:
{evidence}

Return a clear explanation suitable for
clinician review.
"""

    explanation = ollama_service.generate(prompt)
    approval = approve_ai_response(
        user_input="Create a patient-friendly explanation from report evidence.",
        generated_output=explanation,
        source_ids=[],
    )

    if approval["status"] == "blocked_or_review":
        return {
            **approval,
            "approval_required": True,
        }

    return {
        "draft": approval["answer"],
        "status": approval["status"],
        "review_status": "pending_clinician_review",
        "safety": approval["safety"],
        "evaluation": approval["evaluation"],
        "disclaimer": approval["disclaimer"],
        "approval_required": True
    }

def finish_tool() -> dict:

    return {
        "completed": True
    }

def execute_tool(
    tool_name: str,
    arguments: dict,
    state: dict
) -> dict:
    validation = run_safety_checks(
        user_input="Execute the selected healthcare tool.",
        tool_name=tool_name,
        tool_arguments=arguments,
    )
    if not validation["allowed"]:
        raise ValueError(
            "Agent tool request failed safety checks: "
            + "; ".join(validation["reasons"])
        )

    if tool_name == "search_report":

        return search_report(
            state["report_text"],
            arguments.get("query", "")
        )

    if tool_name == "search_knowledge":

        return search_knowledge(
            arguments.get("query", "")
        )

    if tool_name == "summarize_report":

        return summarize_report(
            state["report_text"]
        )

    if tool_name == "draft_explanation":

        return draft_explanation(
            state["report_text"],
            state.get("observations", [])
        )

    if tool_name == "finish":

        return finish_tool()

    raise ValueError(
        f"Tool not permitted: {tool_name}"
    )