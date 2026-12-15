
from langgraph.graph import StateGraph, START, END

from backend.agents.state import AgentState
from backend.agents.planner import plan_next_action
from backend.agents.tools import execute_tool
from backend.guardrails.service import run_safety_checks

def planner_node(state: AgentState):

    result = plan_next_action(dict(state))

    return result

def execute_node(state: AgentState):

    tool_name = state.get("current_tool")
    arguments = state.get("tool_arguments", {})

    if not tool_name:
        return {
            "error": "No tool was selected by the planner",
            "completed": True,
            "execution_trace": (
                state.get("execution_trace", [])
                + [{
                    "event": "execution_failed",
                    "tool": None,
                    "status": "failed",
                    "error": "No tool was selected by the planner"
                }]
            )
        }

    safety = run_safety_checks(
        user_input=state.get("user_request", ""),
        tool_name=tool_name,
        tool_arguments=arguments,
    )
    if not safety["allowed"]:
        blocked_result = {
            "status": "blocked_or_review",
            "message": (
                "This tool request requires safety review "
                "before execution."
            ),
            "reasons": safety["reasons"],
            "safety": safety,
        }
        return {
            "observations": (
                state.get("observations", [])
                + [{"tool": tool_name, "result": blocked_result}]
            ),
            "execution_trace": (
                state.get("execution_trace", [])
                + [{
                    "event": "blocked",
                    "tool": tool_name,
                    "status": "blocked_or_review",
                }]
            ),
            "approval_required": True,
            "completed": True,
        }

    try:

        result = execute_tool(
            tool_name=tool_name,
            arguments=arguments,
            state=dict(state)
        )

        observation = {
            "tool": tool_name,
            "result": result
        }

        trace = {
            "event": "executed",
            "tool": tool_name,
            "status": "success"
        }

        explanation = state.get(
            "patient_explanation_draft", ""
        )
        explanation_status = state.get("patient_explanation_status")
        explanation_safety = state.get("patient_explanation_safety")
        explanation_evaluation = state.get(
            "patient_explanation_evaluation"
        )
        if tool_name == "draft_explanation":
            explanation = result.get("draft", "")
            explanation_status = result.get("status")
            explanation_safety = result.get("safety")
            explanation_evaluation = result.get("evaluation")

        blocked = result.get("status") == "blocked_or_review"

        return {
            "observations": (
                state.get("observations", [])
                + [observation]
            ),

            "execution_trace": (
                state.get("execution_trace", [])
                + [trace]
            ),

            "patient_explanation_draft": explanation,
            "patient_explanation_status": explanation_status,
            "patient_explanation_safety": explanation_safety,
            "patient_explanation_evaluation": explanation_evaluation,

            "approval_required": (
                state.get("approval_required", False)
                or result.get("approval_required", False)
                or blocked
            ),
            "completed": tool_name == "finish" or blocked
        }

    except Exception as exc:

        return {
            "error": str(exc),
            "completed": True,
            "execution_trace": (
                state.get("execution_trace", [])
                + [{
                    "event": "execution_failed",
                    "tool": tool_name,
                    "status": "failed",
                    "error": str(exc)
                }]
            )
        }

def route_after_execution(state: AgentState):

    if state.get("error"):
        return "finalize"

    if state.get("completed"):
        return "finalize"

    if state.get("step_count", 0) >= state.get(
        "max_steps", 6
    ):
        return "finalize"

    return "planner"

def finalize_node(state: AgentState):

    observations = state.get("observations", [])

    if state.get("error"):
        status = "failed"
    elif state.get("approval_required"):
        status = "awaiting_clinician_review"
    elif (
        not state.get("completed")
        and state.get("step_count", 0)
        >= state.get("max_steps", 6)
    ):
        status = "step_limit_reached"
    else:
        status = "completed"

    report_summaries = [
        item["result"]
        for item in observations
        if item["tool"] == "summarize_report"
    ]

    report_searches = [
        item["result"]
        for item in observations
        if item["tool"] == "search_report"
    ]

    knowledge_results = [
        item["result"]
        for item in observations
        if item["tool"] == "search_knowledge"
    ]
    response_evaluations = [
        {
            "tool": item["tool"],
            "status": item["result"].get("status"),
            "evaluation": item["result"]["evaluation"],
        }
        for item in observations
        if item["result"].get("evaluation") is not None
    ]

    answer = {
        "task_id": state.get("task_id"),
        "user_request": state.get("user_request"),
        "summary_results": report_summaries,
        "report_evidence": report_searches,
        "knowledge_results": knowledge_results,
        "execution_trace": state.get(
            "execution_trace", []
        ),
        "steps_executed": state.get(
            "step_count", 0
        ),
        "patient_explanation_draft": state.get(
            "patient_explanation_draft", ""
        ),
        "patient_explanation_status": state.get(
            "patient_explanation_status"
        ),
        "patient_explanation_safety": state.get(
            "patient_explanation_safety"
        ),
        "patient_explanation_evaluation": state.get(
            "patient_explanation_evaluation"
        ),
        "response_evaluations": response_evaluations,
        "automated_checks_disclaimer": (
            "Automated checks do not establish medical accuracy "
            "or clinician approval."
        ),
        "approval_required": state.get(
            "approval_required", False
        ),
        "status": status,
        "error": state.get("error")
    }

    return {
        "final_answer": answer
    }

def build_agent():

    workflow = StateGraph(AgentState)

    workflow.add_node("planner", planner_node)
    workflow.add_node("execute", execute_node)
    workflow.add_node("finalize", finalize_node)

    workflow.add_edge(START, "planner")

    workflow.add_edge("planner", "execute")

    workflow.add_conditional_edges(
        "execute",
        route_after_execution,
        {
            "planner": "planner",
            "finalize": "finalize"
        }
    )

    workflow.add_edge("finalize", END)

    return workflow.compile()

healthcare_agent = build_agent()

def run_agent(
    task_id: str,
    user_request: str,
    report_text: str,
    max_steps: int = 6
):

    initial_state: AgentState = {
        "task_id": task_id,
        "user_request": user_request,
        "report_text": report_text,
        "observations": [],
        "execution_trace": [],
        "step_count": 0,
        "max_steps": max_steps,
        "completed": False,
        "approval_required": False
    }

    result = healthcare_agent.invoke(
        initial_state
    )

    return result["final_answer"]