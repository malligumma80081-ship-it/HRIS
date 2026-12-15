
from typing import TypedDict, Any

class AgentState(TypedDict, total=False):

    task_id: str

    user_request: str

    report_text: str

    current_tool: str

    tool_arguments: dict[str, Any]

    observations: list[dict[str, Any]]

    execution_trace: list[dict[str, Any]]

    step_count: int

    max_steps: int

    completed: bool

    error: str

    final_answer: str

    patient_explanation_draft: str

    patient_explanation_status: str

    patient_explanation_safety: dict[str, Any]

    patient_explanation_evaluation: dict[str, Any]

    approval_required: bool