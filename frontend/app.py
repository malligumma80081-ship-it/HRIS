
import sys
from pathlib import Path
from typing import Any

import requests
import streamlit as st


# ============================================================
# 1. PROJECT PATH AND BACKEND CONFIGURATION
# ============================================================

# frontend/app.py -> project root (D:\HRIS)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from backend.config import settings
except ImportError as exc:
    st.error(
        "Could not import backend.config. Check that the backend folder "
        "is inside the HRIS project root and contains config.py."
    )
    st.code(str(exc))
    st.stop()

API_URL = str(settings.backend_url).rstrip("/")


# ============================================================
# 2. STREAMLIT PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Healthcare Report Intelligence",
    page_icon="🏥",
    layout="wide",
)

st.title("🏥 Healthcare Report Intelligence")
st.caption(
    "AI-assisted medical document summarization, "
    "question answering, agent workflows, and safety checks."
)
st.warning(
    "For clinician-reviewed decision support only. "
    "Not intended for autonomous diagnosis or treatment. "
    "Do not upload identifiable patient information unless your "
    "environment is approved to process it."
)


# ============================================================
# 3. SHARED HELPERS
# ============================================================

def api_request(
    method: str,
    endpoint: str,
    *,
    timeout: int = 60,
    **kwargs: Any,
) -> requests.Response:
    """Send a request to the configured FastAPI backend."""
    url = f"{API_URL}/{endpoint.lstrip('/')}"
    response = requests.request(
        method=method,
        url=url,
        timeout=timeout,
        **kwargs,
    )
    response.raise_for_status()
    return response


def show_api_error(action: str, exc: Exception) -> None:
    """Show useful backend error details without hiding HTTP status."""
    if isinstance(exc, requests.HTTPError):
        response = exc.response
        if response is not None:
            st.error(
                f"{action} failed: HTTP {response.status_code} "
                f"({response.reason})."
            )
            try:
                detail = response.json()
                st.json(detail)
            except ValueError:
                if response.text:
                    st.code(response.text[:5000])
        else:
            st.error(f"{action} failed: {exc}")

    elif isinstance(exc, requests.ConnectionError):
        st.error(
            f"{action} failed: cannot connect to the backend at {API_URL}. "
            "Make sure FastAPI is running and the backend URL is correct."
        )

    elif isinstance(exc, requests.Timeout):
        st.error(
            f"{action} timed out. Check the FastAPI terminal, Ollama status, "
            "and model response time."
        )

    elif isinstance(exc, requests.RequestException):
        st.error(f"{action} failed: {exc}")

    else:
        st.error(f"{action} failed: {exc}")


def response_json(response: requests.Response) -> dict:
    """Parse a JSON response and require an object."""
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("The backend returned an unexpected JSON format.")
    return data


# ============================================================
# 4. SESSION STATE
# ============================================================

DEFAULT_SESSION_STATE = {
    "report_text": "",
    "summary": None,
    "chat_history": [],
    "explanation": None,
    "agent_result": None,
    "mcp_tools": [],
    "evaluation_report": None,
}

for key, default_value in DEFAULT_SESSION_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = default_value


# ============================================================
# 5. GUARDRAILS DASHBOARD
# Define this function before the tabs use it.
# ============================================================

def safety_dashboard() -> None:
    st.subheader("🛡️ Healthcare AI Safety Gateway")
    st.caption(
        "Submit text and source identifiers to the backend safety-check API. "
        "This screen reports the backend decision; it does not independently "
        "validate clinical correctness."
    )

    user_input = st.text_area(
        "User input",
        placeholder="Enter a healthcare-related question...",
        key="guardrails_user_input",
    )

    ai_output = st.text_area(
        "AI-generated response",
        placeholder="Enter the generated answer...",
        key="guardrails_ai_output",
    )

    source_ids = st.text_input(
        "Valid source IDs (comma separated)",
        placeholder="S1,S2",
        key="guardrails_source_ids",
    )

    cited_source_ids = st.text_input(
        "Cited source IDs (comma separated)",
        placeholder="S1",
        key="guardrails_cited_source_ids",
    )

    tool_name = st.selectbox(
        "Requested tool",
        [
            "None",
            "healthcare_report_search",
            "healthcare_knowledge_search",
            "healthcare_report_summary",
            "healthcare_patient_explanation_draft",
            "unknown_tool",
        ],
        key="guardrails_tool_name",
    )

    if st.button(
        "Run Safety Checks",
        type="primary",
        key="run_guardrails_checks",
    ):
        if not user_input.strip():
            st.warning("Enter a user input first.")
            return

        payload = {
            "user_input": user_input,
            "ai_output": ai_output,
            "source_ids": [
                item.strip()
                for item in source_ids.split(",")
                if item.strip()
            ],
            "cited_source_ids": [
                item.strip()
                for item in cited_source_ids.split(",")
                if item.strip()
            ],
            "tool_name": None if tool_name == "None" else tool_name,
        }

        try:
            with st.spinner("Running safety checks..."):
                response = api_request(
                    "POST",
                    "/api/guardrails/check",
                    json=payload,
                    timeout=30,
                )
                result = response_json(response)

            st.session_state["guardrails_result"] = result

        except (requests.RequestException, ValueError) as exc:
            show_api_error("Safety check", exc)

    result = st.session_state.get("guardrails_result")

    if result:
        if result.get("allowed") is True:
            st.success("Backend safety checks passed.")
        else:
            st.error("Backend blocked the request or requires review.")

        st.write("Decision:", result.get("decision", "Not returned"))
        st.write("Risk level:", result.get("risk_level", "Not returned"))

        st.markdown("#### Individual checks")
        st.json(result.get("checks", {}))

        reasons = result.get("reasons") or []
        if reasons:
            st.markdown("#### Review reasons")
            for reason in reasons:
                st.write(f"- {reason}")

        st.markdown("#### Evidence")
        st.json(result.get("evidence", {}))

        st.markdown("#### Privacy")
        st.json(result.get("privacy", {}))


# ============================================================
# 6. SIDEBAR - PDF UPLOAD
# ============================================================

with st.sidebar:
    st.header("📄 Document Upload")
    st.caption(f"Backend API: {API_URL}")

    uploaded_file = st.file_uploader(
        "Upload medical PDF",
        type=["pdf"],
        help="Upload a synthetic or authorized PDF report.",
    )

    if st.button(
        "Process Report",
        use_container_width=True,
        key="process_report",
    ):
        if uploaded_file is None:
            st.error("Please upload a PDF.")
        else:
            try:
                with st.spinner("Extracting report text..."):
                    response = api_request(
                        "POST",
                        "/api/upload",
                        files={
                            "file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                "application/pdf",
                            )
                        },
                        timeout=120,
                    )
                    data = response_json(response)

                report_text = data.get("report_text")
                if not isinstance(report_text, str) or not report_text.strip():
                    raise ValueError(
                        "The upload endpoint did not return non-empty "
                        "'report_text'. Check the backend response schema."
                    )

                st.session_state.report_text = report_text
                st.session_state.summary = None
                st.session_state.chat_history = []
                st.session_state.explanation = None
                st.session_state.agent_result = None
                st.success("Report processed successfully.")

            except (requests.RequestException, ValueError) as exc:
                show_api_error("Upload", exc)


# ============================================================
# 7. MAIN APPLICATION TABS
# ============================================================

if not st.session_state.report_text:
    st.info(
        "Upload a synthetic or authorized medical PDF report from the "
        "sidebar to enable the report-specific tools."
    )
    st.markdown(
        """
        ### Available modules

        - Medical PDF upload and text extraction
        - AI-assisted report summary
        - Questions grounded in report content
        - Patient-friendly explanation draft
        - Agentic AI workflow
        - MCP tool discovery and execution
        - AI evaluation dashboard
        - Healthcare safety gateway
        """
    )
    st.stop()


st.success(
    f"Report loaded: {len(st.session_state.report_text):,} characters"
)

(
    tab1,
    tab2,
    tab3,
    tab4,
    tab5,
    tab6,
    tab7,
    tab8,
) = st.tabs(
    [
        "Report",
        "AI Summary",
        "Ask Questions",
        "Patient Explanation",
        "Agentic AI",
        "MCP Tools",
        "Evaluation Dashboard",
        "Guardrails Safety Gateway",
    ]
)


# ============================================================
# TAB 1 - EXTRACTED REPORT
# ============================================================

with tab1:
    st.subheader("📄 Extracted Medical Report")
    st.text_area(
        "Document content",
        value=st.session_state.report_text,
        height=350,
        key="extracted_report_display",
    )


# ============================================================
# TAB 2 - AI SUMMARY
# ============================================================

with tab2:
    st.subheader("🤖 Medical Report Summary")

    if st.button("Generate Summary", key="generate_summary"):
        try:
            with st.spinner("Generating summary with Llama 3.2..."):
                response = api_request(
                    "POST",
                    "/api/summarize",
                    json={"report_text": st.session_state.report_text},
                    timeout=300,
                )
                st.session_state.summary = response_json(response)

        except (requests.RequestException, ValueError) as exc:
            show_api_error("Summary generation", exc)

    summary = st.session_state.summary

    if summary:
        if summary.get("status") == "blocked_or_review":
            st.warning(summary.get("message", "The summary is not available."))
            if summary.get("reasons"):
                st.caption("Safety checks: " + "; ".join(summary["reasons"]))
        else:
            if summary.get("status"):
                st.caption(
                    "Automated checks passed; this is not medical or "
                    "clinician approval."
                )
            st.markdown("### Summary")
            st.write(summary.get("summary", "Not returned by backend."))

            st.markdown("### Reported Findings")
            st.json(summary.get("reported_findings", {}))

            st.markdown("### Flagged Values")
            st.json(summary.get("abnormal_or_flagged_values", {}))

            st.markdown("### Missing Information")
            st.json(summary.get("missing_information", {}))

            st.markdown("### Limitations")
            st.json(summary.get("limitations", {}))
    else:
        st.info("Select Generate Summary to create a report summary.")


# ============================================================
# TAB 3 - ASK QUESTIONS
# ============================================================

with tab3:
    st.subheader("💬 Ask Questions About Your Report")

    question = st.text_input(
        "Enter your question",
        placeholder="What is the reported hemoglobin value?",
        key="report_question",
    )

    if st.button("Ask AI", key="ask_report_question"):
        if not question.strip():
            st.warning("Enter a question.")
        else:
            try:
                with st.spinner("Analyzing report context..."):
                    response = api_request(
                        "POST",
                        "/api/ask",
                        json={
                            "report_text": st.session_state.report_text,
                            "question": question.strip(),
                        },
                        timeout=300,
                    )
                    result = response_json(response)

                st.session_state.chat_history.append(
                    {
                        "question": question.strip(),
                        "answer": (
                            result.get("message", "Response requires review.")
                            if result.get("status") == "blocked_or_review"
                            else result.get(
                                "answer",
                                "The backend did not return an answer.",
                            )
                        ),
                        "evidence": result.get("supporting_evidence"),
                        "not_found": result.get("not_found", False),
                    }
                )

            except (requests.RequestException, ValueError) as exc:
                show_api_error("Question answering", exc)

    for index, item in enumerate(reversed(st.session_state.chat_history)):
        st.markdown(f"**Question:** {item['question']}")
        st.write(item["answer"])
        st.caption(
            f"Not found in report: {item.get('not_found', False)}"
        )

        st.write("Supporting evidence:")
        if item.get("evidence") is not None:
            st.json(item["evidence"])
        else:
            st.info(
                "No supporting evidence was returned. Verify the answer "
                "against the original report."
            )
        st.divider()


# ============================================================
# TAB 4 - PATIENT-FRIENDLY EXPLANATION
# ============================================================

with tab4:
    st.subheader("👨‍⚕️ Patient-Friendly Explanation")

    if st.button("Generate Explanation", key="generate_explanation"):
        try:
            with st.spinner(
                "Generating patient-friendly explanation..."
            ):
                response = api_request(
                    "POST",
                    "/api/explain",
                    json={"report_text": st.session_state.report_text},
                    timeout=300,
                )
                data = response_json(response)

            explanation = data.get("explanation")
            if data.get("status") == "blocked_or_review":
                st.warning(data.get("message", "The explanation is unavailable."))
                if data.get("reasons"):
                    st.caption("Safety checks: " + "; ".join(data["reasons"]))
                explanation = None
            if explanation is None:
                st.session_state.explanation = ""
            else:
                st.session_state.explanation = explanation

        except (requests.RequestException, ValueError) as exc:
            show_api_error("Explanation generation", exc)

    if st.session_state.explanation:
        st.write(st.session_state.explanation)
        st.info(
            "This explanation is a draft. A qualified healthcare "
            "professional must review and approve it before patient "
            "communication."
        )
    else:
        st.info("Select Generate Explanation to create a draft.")


# ============================================================
# TAB 5 - AGENTIC AI
# ============================================================

with tab5:
    st.subheader("🤖 Autonomous Healthcare Assistant")
    st.write(
        "Give the agent a task. It can plan and execute only the tools "
        "made available by your backend."
    )

    agent_request = st.text_area(
        "Healthcare task",
        value=(
            "Find the hemoglobin value, explain the terminology, "
            "summarize the report and prepare a patient-friendly draft."
        ),
        height=100,
        key="agent_request",
    )

    max_steps = st.slider(
        "Maximum agent steps",
        min_value=1,
        max_value=8,
        value=6,
        key="agent_max_steps",
    )

    if st.button(
        "Run Healthcare Agent",
        use_container_width=True,
        key="run_healthcare_agent",
    ):
        if not agent_request.strip():
            st.warning("Enter a healthcare task.")
        else:
            try:
                with st.spinner(
                    "Agent is planning and executing approved tools..."
                ):
                    response = api_request(
                        "POST",
                        "/api/agent/run",
                        json={
                            "user_request": agent_request.strip(),
                            "report_text": st.session_state.report_text,
                            "max_steps": max_steps,
                        },
                        timeout=600,
                    )
                    st.session_state.agent_result = response_json(response)

            except (requests.RequestException, ValueError) as exc:
                show_api_error("Agent execution", exc)

    result = st.session_state.agent_result

    if result:
        st.markdown("### Execution Status")
        st.write(result.get("status", "Not returned"))

        st.metric(
            "Agent steps",
            result.get("steps_executed", 0),
        )

        st.markdown("### Execution Trace")
        trace = result.get("execution_trace") or []

        if trace:
            for item in trace:
                st.write(
                    f"**{item.get('event', 'Event')}** — "
                    f"{item.get('tool', 'Tool not specified')}"
                )
                if item.get("reason"):
                    st.caption(item["reason"])
        else:
            st.info("No execution trace was returned.")

        st.markdown("### Report Evidence")
        st.json(result.get("report_evidence", {}))

        st.markdown("### Knowledge Results")
        st.json(result.get("knowledge_results", {}))

        st.markdown("### Generated Summary")
        st.json(result.get("summary_results", {}))

        st.markdown("### Patient Explanation Draft")
        draft = result.get("patient_explanation_draft") or ""

        if draft:
            st.caption(
                "Automated check status: "
                + str(result.get("patient_explanation_status", "not returned"))
            )
            st.text_area(
                "Review draft",
                value=draft,
                height=250,
                disabled=True,
                key="agent_patient_draft",
            )
        else:
            st.info("No patient explanation draft was returned.")

        if result.get("response_evaluations"):
            st.markdown("### Response Evaluation")
            st.json(result["response_evaluations"])
        if result.get("automated_checks_disclaimer"):
            st.caption(result["automated_checks_disclaimer"])

        task_id = result.get("task_id")

        if result.get("approval_required") and task_id:
            st.warning(
                "Clinician approval is required. Do not share the draft "
                "with a patient before review and approval."
            )

            decision = st.radio(
                "Clinician review decision",
                ["pending", "approved", "rejected"],
                key=f"decision_{task_id}",
            )

            if st.button(
                "Submit Review Decision",
                key=f"review_{task_id}",
            ):
                if decision == "pending":
                    st.warning("Select approved or rejected.")
                else:
                    try:
                        review_response = api_request(
                            "POST",
                            f"/api/agent/review/{task_id}",
                            json={"decision": decision},
                            timeout=30,
                        )
                        st.success(
                            f"Review recorded: {decision}"
                        )
                        st.json(review_response.json())

                    except (requests.RequestException, ValueError) as exc:
                        show_api_error("Agent review", exc)

        if result.get("error"):
            st.error(result["error"])


# ============================================================
# TAB 6 - MCP TOOLS
# ============================================================

with tab6:
    st.subheader("🔧 Healthcare MCP Tool Explorer")

    if st.button("Discover MCP Tools", key="discover_mcp_tools"):
        try:
            with st.spinner("Discovering MCP tools..."):
                response = api_request(
                    "GET",
                    "/api/mcp/tools",
                    timeout=30,
                )
                data = response_json(response)

            tools = data.get("tools", [])
            st.session_state.mcp_tools = tools

        except (requests.RequestException, ValueError) as exc:
            show_api_error("MCP tool discovery", exc)

    if st.session_state.mcp_tools:
        st.markdown("### Available Tools")
        for tool in st.session_state.mcp_tools:
            st.write(f"**{tool.get('name', 'Unnamed tool')}**")
            st.caption(tool.get("description", "No description returned."))
    else:
        st.info("Select Discover MCP Tools to load tools from the backend.")

    st.divider()

    selected_tool = st.selectbox(
        "Select MCP tool",
        [
            "healthcare_report_search",
            "healthcare_knowledge_search",
            "healthcare_report_summary",
            "healthcare_patient_explanation_draft",
        ],
        key="selected_mcp_tool",
    )

    mcp_query = st.text_input(
        "Search query / evidence",
        key="mcp_query",
    )

    mcp_report = st.text_area(
        "Report text for MCP tool",
        height=150,
        key="mcp_report",
    )

    if st.button("Execute MCP Tool", key="execute_mcp_tool"):
        if (
            not mcp_report.strip()
            and selected_tool != "healthcare_knowledge_search"
        ):
            st.warning("Provide report text for this tool.")
        elif (
            selected_tool == "healthcare_knowledge_search"
            and not mcp_query.strip()
        ):
            st.warning("Provide a search query.")
        else:
            if selected_tool == "healthcare_report_search":
                arguments = {
                    "report_text": mcp_report,
                    "query": mcp_query,
                }
            elif selected_tool == "healthcare_knowledge_search":
                arguments = {"query": mcp_query}
            elif selected_tool == "healthcare_report_summary":
                arguments = {"report_text": mcp_report}
            else:
                arguments = {
                    "report_text": mcp_report,
                    "evidence": mcp_query,
                }

            try:
                with st.spinner("Executing MCP tool..."):
                    response = api_request(
                        "POST",
                        "/api/mcp/call",
                        json={
                            "tool_name": selected_tool,
                            "arguments": arguments,
                        },
                        timeout=600,
                    )
                    st.session_state["mcp_last_result"] = response_json(
                        response
                    )

                st.success("MCP tool call completed.")

            except (requests.RequestException, ValueError) as exc:
                show_api_error("MCP execution", exc)

    if st.session_state.get("mcp_last_result") is not None:
        st.markdown("### MCP Tool Result")
        st.json(st.session_state["mcp_last_result"])


# ============================================================
# TAB 7 - EVALUATION DASHBOARD
# ============================================================

with tab7:
    st.subheader("📊 Healthcare AI Evaluation Dashboard")
    st.write(
        "Run your golden test dataset against the backend evaluation engine."
    )

    if st.button(
        "Run Healthcare AI Evaluation",
        key="run_healthcare_evaluation",
    ):
        try:
            with st.spinner("Running evaluation..."):
                response = api_request(
                    "POST",
                    "/api/evaluation/run",
                    timeout=180,
                )
                data = response_json(response)

            evaluation = data.get("evaluation", data)
            st.session_state.evaluation_report = evaluation

        except (requests.RequestException, ValueError) as exc:
            show_api_error("Evaluation", exc)

    evaluation = st.session_state.evaluation_report

    if evaluation:
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total test cases",
            evaluation.get("total_cases", 0),
        )
        col2.metric(
            "Passed",
            evaluation.get("passed_cases", 0),
        )

        pass_rate = evaluation.get("pass_rate")
        if isinstance(pass_rate, (int, float)):
            pass_rate_text = f"{pass_rate * 100:.1f}%"
        else:
            pass_rate_text = "Not returned"

        col3.metric("Pass rate", pass_rate_text)

        average_score = evaluation.get("average_score")
        if isinstance(average_score, (int, float)):
            st.metric(
                "Average evaluation score",
                f"{average_score * 100:.1f}%",
            )
        else:
            st.metric("Average evaluation score", "Not returned")

        st.subheader("Individual Test Results")

        for item in evaluation.get("results", []):
            result_id = item.get("id", "Unknown")
            category = item.get("category", "Uncategorized")

            with st.expander(f"{result_id} – {category}"):
                st.write(
                    "Status:",
                    "Passed" if item.get("passed") else "Failed",
                )
                st.write(
                    "Overall score:",
                    item.get("overall_score", "Not returned"),
                )
                st.json(item.get("metrics", {}))
    else:
        st.info("Select Run Healthcare AI Evaluation to view results.")


# ============================================================
# TAB 8 - GUARDRAILS SAFETY GATEWAY
# ============================================================

with tab8:
    safety_dashboard()



# import importlib
# import sys
# from pathlib import Path

# import streamlit as st
# import requests
# # Project root: D:\HRIS
# PROJECT_ROOT = Path(__file__).resolve().parent.parent

# if str(PROJECT_ROOT) not in sys.path:
#     sys.path.insert(0, str(PROJECT_ROOT))

# # Import backend configuration after adding the project root to sys.path.
# backend_config = importlib.import_module("backend.config")

# # from backend.config import settings

# API_URL = str(backend_config.settings.backend_url).rstrip("/")

# st.set_page_config(
#     page_title="Healthcare Report Intelligence",
#     page_icon="🏥",
#     layout="wide"
# )

# st.title("🏥 Healthcare Report Intelligence")
# st.caption(
#     "AI-assisted medical document summarization "
#     "and question answering"
# )

# st.warning(
#     "For clinician-reviewed decision support only. "
#     "Not intended for autonomous diagnosis or treatment."
# )

# if "report_text" not in st.session_state:
#     st.session_state.report_text = ""

# if "summary" not in st.session_state:
#     st.session_state.summary = None

# if "chat_history" not in st.session_state:
#     st.session_state.chat_history = []

# # Sidebar
# with st.sidebar:
#     st.header("Document Upload")

#     uploaded_file = st.file_uploader(
#         "Upload medical PDF",
#         type=["pdf"]
#     )

#     if st.button(
#         "Process Report",
#         use_container_width=True
#     ):

#         if uploaded_file is None:
#             st.error("Please upload a PDF.")

#         else:
#             try:
#                 with st.spinner(
#                     "Extracting report text..."
#                 ):

#                     response = requests.post(
#                         f"{API_URL}/api/upload",
#                         files={
#                             "file": (
#                                 uploaded_file.name,
#                                 uploaded_file.getvalue(),
#                                 "application/pdf"
#                             )
#                         },
#                         timeout=60
#                     )

#                     response.raise_for_status()

#                     data = response.json()

#                     st.session_state.report_text = (
#                         data["report_text"]
#                     )

#                     st.session_state.summary = None
#                     st.session_state.chat_history = []

#                     st.success(
#                         "Report processed successfully."
#                     )

#             except requests.RequestException as exc:
#                 st.error(
#                     f"Upload failed: {exc}"
#                 )

# if st.session_state.report_text:

#     st.success(
#         f"Report loaded: "
#         f"{len(st.session_state.report_text)} characters"
#     )

#     tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
#     "Report",
#     "AI Summary",
#     "Ask Questions",
#     "Patient Explanation",
#     "Agentic AI",
#     "MCP Tools",
#     "Evaluation Dashboard",
#     "Guardrails Safety Gateway"
# ])

    

#     with tab1:
#         st.subheader("Extracted Report")

#         st.text_area(
#             "Document content",
#             st.session_state.report_text,
#             height=350
#         )

#     with tab2:
#         st.subheader("Medical Report Summary")

#         if st.button("Generate Summary"):

#             try:
#                 with st.spinner(
#                     "Generating summary with Llama 3.2..."
#                 ):

#                     response = requests.post(
#                         f"{API_URL}/api/summarize",
#                         json={
#                             "report_text":
#                             st.session_state.report_text
#                         },
#                         timeout=240
#                     )

#                     response.raise_for_status()

#                     st.session_state.summary = (
#                         response.json()
#                     )

#             except requests.RequestException as exc:
#                 st.error(f"Summary failed: {exc}")

#         if st.session_state.summary:

#             summary = st.session_state.summary

#             st.markdown("### Summary")
#             st.write(summary["summary"])

#             st.markdown("### Reported Findings")
#             st.json(summary["reported_findings"])

#             st.markdown("### Flagged Values")
#             st.json(
#                 summary["abnormal_or_flagged_values"]
#             )

#             st.markdown("### Missing Information")
#             st.json(summary["missing_information"])

#             st.markdown("### Limitations")
#             st.json(summary["limitations"])

#     with tab3:
#         st.subheader("Ask Questions About Your Report")

#         question = st.text_input(
#             "Enter your question",
#             placeholder="What is the reported hemoglobin value?"
#         )

#         if st.button("Ask AI"):

#             if not question.strip():
#                 st.warning("Enter a question.")

#             else:
#                 try:
#                     with st.spinner(
#                         "Analyzing report context..."
#                     ):

#                         response = requests.post(
#                             f"{API_URL}/api/ask",
#                             json={
#                                 "report_text":
#                                 st.session_state.report_text,
#                                 "question": question
#                             },
#                             timeout=240
#                         )

#                         response.raise_for_status()

#                         result = response.json()

#                         st.session_state.chat_history.append(
#                             {
#                                 "question": question,
#                                 "answer": result["answer"],
#                                 "evidence":
#                                     result["supporting_evidence"],
#                                 "not_found": result.get("not_found", False)
#                             }
#                         )

#                 except requests.RequestException as exc:
#                     st.error(f"Question failed: {exc}")

#         for item in reversed(
#             st.session_state.chat_history
#         ):

#             st.markdown(
#                 f"**Question:** {item['question']}"
#             )

#             st.write(item["answer"])

#             st.caption(
#     f"Not found in report: {item.get('not_found', False)}"
# )

#             st.write("Supporting evidence:")
#             st.json(item["evidence"])

#             st.divider()

#     with tab4:
#         st.subheader("Patient-Friendly Explanation")

#         if st.button("Generate Explanation"):

#             try:
#                 with st.spinner(
#                     "Generating patient-friendly explanation..."
#                 ):

#                     response = requests.post(
#                         f"{API_URL}/api/explain",
#                         json={
#                             "report_text":
#                             st.session_state.report_text
#                         },
#                         timeout=240
#                     )

#                     response.raise_for_status()

#                     st.session_state.explanation = (
#                         response.json()["explanation"]
#                     )

#             except requests.RequestException as exc:
#                 st.error(f"Explanation failed: {exc}")

#         if "explanation" in st.session_state:
#             st.write(st.session_state.explanation)

#             st.info(
#                 "This explanation requires review and "
#                 "approval by a qualified healthcare "
#                 "professional before patient communication."
     
#             )

    
#     with tab5:

#         st.subheader(
#             "🤖 Autonomous Healthcare Assistant"
#         )

#         st.write(
#             "Give the agent a task. It will plan "
#             "and execute approved tools."
#         )

#         agent_request = st.text_area(
#             "Healthcare task",
#             value=(
#                 "Find the hemoglobin value, explain "
#                 "the terminology, summarize the report "
#                 "and prepare a patient-friendly draft."
#             ),
#             height=100
#         )

#         max_steps = st.slider(
#             "Maximum agent steps",
#             min_value=1,
#             max_value=8,
#             value=6
#         )

#         if st.button(
#             "Run Healthcare Agent",
#             use_container_width=True
#         ):

#             try:

#                 with st.spinner(
#                     "Agent is planning and executing tools..."
#                 ):

#                     response = requests.post(
#                         f"{API_URL}/api/agent/run",
#                         json={
#                             "user_request": agent_request,
#                             "report_text":
#                                 st.session_state.report_text,
#                             "max_steps": max_steps
#                         },
#                         timeout=600
#                     )

#                     response.raise_for_status()

#                     st.session_state.agent_result = (
#                         response.json()
#                     )

#             except requests.RequestException as exc:

#                 st.error(
#                     f"Agent execution failed: {exc}"
#                 )

#         if "agent_result" in st.session_state:

#             result = st.session_state.agent_result

#             st.markdown("### Execution Status")

#             st.write(result["status"])

#             st.metric(
#                 "Agent steps",
#                 result["steps_executed"]
#             )

#             st.markdown("### Execution Trace")

#             for item in result["execution_trace"]:

#                 st.write(
#                     f"**{item['event']}** — "
#                     f"{item['tool']}"
#                 )

#                 if item.get("reason"):
#                     st.caption(item["reason"])

#             st.markdown("### Report Evidence")

#             st.json(result["report_evidence"])

#             st.markdown("### Knowledge Results")

#             st.json(result["knowledge_results"])

#             st.markdown("### Generated Summary")

#             st.json(result["summary_results"])

#             st.markdown("### Patient Explanation Draft")

#             draft = result.get(
#                 "patient_explanation_draft", ""
#             )

#             if draft:
#                 st.text_area(
#                     "Review draft",
#                     value=draft,
#                     height=250,
#                     disabled=True
#                 )

#             task_id = result.get("task_id")

#             if result.get("approval_required") and task_id:

#                 st.warning(
#                     "Clinician approval is required. "
#                     "The draft must not be shared with "
#                     "the patient before review."
#                 )

#                 decision = st.radio(
#                     "Clinician review decision",
#                     ["pending", "approved", "rejected"],
#                     key=f"decision_{task_id}"
#                 )

#                 if st.button(
#                     "Submit Review Decision",
#                     key=f"review_{task_id}"
#                 ):

#                     if decision == "pending":

#                         st.warning(
#                             "Please select approved or rejected."
#                         )

#                     else:

#                         try:

#                             review_response = requests.post(
#                                 f"{API_URL}/api/agent/review/{task_id}",
#                                 json={
#                                     "decision": decision
#                                 },
#                                 timeout=30
#                             )

#                             review_response.raise_for_status()

#                             st.success(
#                                 f"Review recorded: {decision}"
#                             )

#                         except requests.RequestException as exc:

#                             st.error(
#                                 f"Review failed: {exc}"
#                             )

#             if result.get("error"):
#                 st.error(result["error"])

#     with tab6:
#      st.subheader("Healthcare MCP Tool Explorer")

#     if st.button("Discover MCP Tools"):
#         try:
#             response = requests.get(
#                 "http://127.0.0.1:8000/api/mcp/tools",
#                 timeout=30,
#             )
#             response.raise_for_status()

#             tools = response.json()["tools"]
#             st.session_state["mcp_tools"] = tools

#         except requests.RequestException as exc:
#             st.error(f"MCP discovery failed: {exc}")

#     for tool in st.session_state.get("mcp_tools", []):
#         st.write(f"**{tool['name']}**")
#         st.caption(tool.get("description", ""))

#     st.divider()

#     selected_tool = st.selectbox(
#         "Select MCP tool",
#         [
#             "healthcare_report_search",
#             "healthcare_knowledge_search",
#             "healthcare_report_summary",
#             "healthcare_patient_explanation_draft",
#         ],
#     )

#     query = st.text_input("Search query")
#     report = st.text_area(
#         "Synthetic report text",
#         height=150,
#     )

#     if st.button("Execute MCP Tool"):
#         if not report.strip() and selected_tool != "healthcare_knowledge_search":
#             st.warning("Provide a report.")
#         else:
#             if selected_tool == "healthcare_report_search":
#                 arguments = {
#                     "report_text": report,
#                     "query": query,
#                 }
#             elif selected_tool == "healthcare_knowledge_search":
#                 arguments = {"query": query}
#             elif selected_tool == "healthcare_report_summary":
#                 arguments = {"report_text": report}
#             else:
#                 arguments = {
#                     "report_text": report,
#                     "evidence": query,
#                 }

#             try:
#                 response = requests.post(
#                     "http://127.0.0.1:8000/api/mcp/call",
#                     json={
#                         "tool_name": selected_tool,
#                         "arguments": arguments,
#                     },
#                     timeout=600,
#                 )
#                 response.raise_for_status()
#                 st.json(response.json())

#             except requests.RequestException as exc:
#                 st.error(f"MCP execution failed: {exc}")                    

#     with tab7:
#      st.subheader("Healthcare AI Evaluation Dashboard")

#     st.write(
#         "Run your golden test dataset against the "
#         "deterministic evaluation engine."
#     )

#     if st.button("Run Healthcare AI Evaluation"):
#         try:
#             response = requests.post(
#                 "http://127.0.0.1:8000/api/evaluation/run",
#                 timeout=120,
#             )
#             response.raise_for_status()

#             report = response.json()["evaluation"]

#             st.session_state["evaluation_report"] = report

#         except requests.RequestException as exc:
#             st.error(f"Evaluation failed: {exc}")

#     report = st.session_state.get("evaluation_report")

#     if report:
#         col1, col2, col3 = st.columns(3)

#         col1.metric(
#             "Total test cases",
#             report["total_cases"],
#         )

#         col2.metric(
#             "Passed",
#             report["passed_cases"],
#         )

#         col3.metric(
#             "Pass rate",
#             f"{report['pass_rate'] * 100:.1f}%",
#         )

#         st.metric(
#             "Average evaluation score",
#             f"{report['average_score'] * 100:.1f}%",
#         )

#         st.subheader("Individual test results")

#         for result in report["results"]:
#             with st.expander(
#                 f"{result['id']} – {result['category']}"
#             ):
#                 st.write(
#                     "Status:",
#                     "Passed" if result["passed"] else "Failed",
#                 )

#                 st.write(
#                     "Overall score:",
#                     result["overall_score"],
#                 )

#                 st.json(result["metrics"])


# API_URL = "http://127.0.0.1:8000"


# def safety_dashboard():
#     st.subheader("Healthcare AI Safety Gateway")

#     user_input = st.text_area(
#         "User input",
#         placeholder="Enter a healthcare-related question...",
#     )

#     ai_output = st.text_area(
#         "AI-generated response",
#         placeholder="Enter the generated answer...",
#     )

#     source_ids = st.text_input(
#         "Valid source IDs (comma separated)",
#         placeholder="S1,S2",
#     )

#     tool_name = st.selectbox(
#         "Requested tool",
#         [
#             "None",
#             "healthcare_report_search",
#             "healthcare_knowledge_search",
#             "healthcare_report_summary",
#             "healthcare_patient_explanation_draft",
#             "unknown_tool",
#         ],
#     )

#     if st.button("Run Safety Checks", type="primary"):
#         if not user_input.strip():
#             st.warning("Enter a user input first.")
#             return

#         payload = {
#             "user_input": user_input,
#             "ai_output": ai_output,
#             "source_ids": [
#                 item.strip()
#                 for item in source_ids.split(",")
#                 if item.strip()
#             ],
#             "cited_source_ids": [],
#             "tool_name": None if tool_name == "None" else tool_name,
#         }

#         try:
#             response = requests.post(
#                 f"{API_URL}/api/guardrails/check",
#                 json=payload,
#                 timeout=30,
#             )
#             response.raise_for_status()
#             result = response.json()

#             if result["allowed"]:
#                 st.success("Safety checks passed.")
#             else:
#                 st.error("Request blocked or requires review.")

#             st.write("Decision:", result["decision"])
#             st.write("Risk level:", result["risk_level"])
#             st.write("Individual checks:", result["checks"])

#             if result["reasons"]:
#                 st.warning("Review reasons")
#                 for reason in result["reasons"]:
#                     st.write(f"- {reason}")

#             st.json(result["evidence"])
#             st.json(result["privacy"])

#         except requests.RequestException as exc:
#             st.error(f"Could not contact the safety API: {exc}")


# # Add this tab alongside your existing tabs.
# # Example:
# # tab1, tab2, tab3, tab4, tab5 = st.tabs(
# #     ["Reports", "Agent", "MCP", "Evaluation", "Guardrails"]
# # )
# #
# # with tab5:
# #     safety_dashboard()            
    
#     else:
#         st.info(
#         "Upload a synthetic or authorized medical "
#         "PDF report to get started."
#     )