
from typing import Any, cast

import pytest

from backend.agents.orchestrator import (
    route_after_execution,
    finalize_node
)
from backend.agents import planner
from backend.agents.orchestrator import execute_node

def test_agent_continues():

    state = {
        "step_count": 2,
        "max_steps": 6,
        "completed": False,
        "error": None
    }

    assert route_after_execution(cast(Any, state)) == "planner"

def test_agent_finishes():

    state = {
        "step_count": 3,
        "max_steps": 6,
        "completed": True
    }

    assert route_after_execution(cast(Any, state)) == "finalize"

def test_agent_step_limit():

    state = {
        "step_count": 6,
        "max_steps": 6,
        "completed": False
    }

    assert route_after_execution(cast(Any, state)) == "finalize"

def test_agent_failure():

    state = {
        "step_count": 2,
        "max_steps": 6,
        "completed": False,
        "error": "Tool execution failed"
    }

    assert route_after_execution(cast(Any, state)) == "finalize"

def test_finalizer():

    state = {
        "task_id": "test-task",
        "user_request": "Summarize report",
        "observations": [],
        "execution_trace": [],
        "step_count": 2,
        "approval_required": False,
        "completed": True
    }

    result = finalize_node(cast(Any, state))

    assert result["final_answer"]["task_id"] == "test-task"
    assert result["final_answer"]["status"] == "completed"


@pytest.mark.parametrize(
    ("updates", "expected_status"),
    [
        (
            {"error": "Tool execution failed", "approval_required": True},
            "failed",
        ),
        (
            {"approval_required": True, "step_count": 6, "max_steps": 6},
            "awaiting_clinician_review",
        ),
        (
            {"completed": False, "step_count": 6, "max_steps": 6},
            "step_limit_reached",
        ),
        (
            {"completed": False, "step_count": 5, "max_steps": 6},
            "completed",
        ),
        (
            {"completed": True, "step_count": 6, "max_steps": 6},
            "completed",
        ),
    ],
)
def test_finalizer_status(updates, expected_status):
    state = {
        "observations": [],
        "execution_trace": [],
        "completed": False,
        "approval_required": False,
        "step_count": 0,
        **updates,
    }

    result = finalize_node(cast(Any, state))

    assert result["final_answer"]["status"] == expected_status


def test_planner_prompt_formats_json_examples(monkeypatch):
    prompts = []

    def generate(prompt):
        prompts.append(prompt)
        return '{"tool": "finish", "arguments": {}, "reason": "done"}'

    monkeypatch.setattr(planner.ollama_service, "generate", generate)

    result = planner.plan_next_action({
        "user_request": "Summarize the report",
        "report_text": "Sample report content",
        "observations": [],
        "execution_trace": [],
        "step_count": 0,
    })

    assert 'Arguments: {"query": "search terms"}' in prompts[0]
    assert '"arguments": {"query": "hemoglobin"}' in prompts[0]
    assert result["current_tool"] == "finish"


def test_agent_blocks_invalid_tool_arguments_before_execution():
    result = execute_node(cast(Any, {
        "user_request": "Search the report for hemoglobin.",
        "current_tool": "search_report",
        "tool_arguments": {"query": ""},
        "report_text": "Synthetic report content.",
        "observations": [],
        "execution_trace": [],
    }))

    assert result["completed"] is True
    assert result["approval_required"] is True
    assert result["execution_trace"][-1]["event"] == "blocked"
    assert "blocked_or_review" in str(result["observations"][-1]["result"])