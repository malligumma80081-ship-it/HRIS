
# import sys
# import importlib
# from pathlib import Path

# import streamlit as st
# import requests

# # ============================================================
# # 1. FIX PYTHON IMPORT PATH
# # ============================================================

# # Project root: D:\HRIS
# PROJECT_ROOT = Path(__file__).resolve().parent.parent

# if str(PROJECT_ROOT) not in sys.path:
#     sys.path.insert(0, str(PROJECT_ROOT))

# # Import backend configuration after adding the project root to sys.path.
# backend_config = importlib.import_module("backend.config")


# # ============================================================
# # 2. CONFIGURATION
# # ============================================================

# API_URL = str(backend_config.settings.backend_url).rstrip("/")

# st.set_page_config(
#     page_title="Healthcare Report Intelligence",
#     page_icon="🏥",
#     layout="wide"
# )


# # ============================================================
# # 3. APPLICATION HEADER
# # ============================================================

# st.title("🏥 Healthcare Report Intelligence")

# st.caption(
#     "AI-assisted medical document summarization "
#     "and question answering"
# )

# st.warning(
#     "For clinician-reviewed decision support only. "
#     "Not intended for autonomous diagnosis or treatment."
# )


# # ============================================================
# # 4. SESSION STATE
# # ============================================================

# if "report_text" not in st.session_state:
#     st.session_state.report_text = ""

# if "summary" not in st.session_state:
#     st.session_state.summary = None

# if "chat_history" not in st.session_state:
#     st.session_state.chat_history = []

# if "explanation" not in st.session_state:
#     st.session_state.explanation = None


# # ============================================================
# # 5. SIDEBAR - DOCUMENT UPLOAD
# # ============================================================

# with st.sidebar:

#     st.header("📄 Document Upload")

#     st.caption(f"Backend API: {API_URL}")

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

#                     if "report_text" not in data:
#                         raise ValueError(
#                             "Backend response does not contain report_text."
#                         )

#                     st.session_state.report_text = (
#                         data["report_text"]
#                     )

#                     st.session_state.summary = None

#                     st.session_state.chat_history = []

#                     st.session_state.explanation = None

#                     st.success(
#                         "Report processed successfully."
#                     )

#             except requests.RequestException as exc:

#                 st.error(
#                     f"Upload failed: {exc}"
#                 )

#             except (ValueError, KeyError) as exc:

#                 st.error(
#                     f"Invalid backend response: {exc}"
#                 )


# # ============================================================
# # 6. MAIN APPLICATION
# # ============================================================

# if st.session_state.report_text:

#     st.success(
#         f"Report loaded: "
#         f"{len(st.session_state.report_text)} characters"
#     )

#     tab1, tab2, tab3, tab4 = st.tabs(
#         [
#             "📄 Report",
#             "🤖 AI Summary",
#             "💬 Ask Questions",
#             "👨‍⚕️ Patient Explanation"
#         ]
#     )

#     # ========================================================
#     # TAB 1 - EXTRACTED REPORT
#     # ========================================================

#     with tab1:

#         st.subheader("Extracted Medical Report")

#         st.text_area(
#             "Document content",
#             st.session_state.report_text,
#             height=350
#         )

#     # ========================================================
#     # TAB 2 - AI SUMMARY
#     # ========================================================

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
#                                 st.session_state.report_text
#                         },
#                         timeout=240
#                     )

#                     response.raise_for_status()

#                     st.session_state.summary = (
#                         response.json()
#                     )

#             except requests.RequestException as exc:

#                 st.error(
#                     f"Summary failed: {exc}"
#                 )

#         if st.session_state.summary:

#             summary = st.session_state.summary

#             st.markdown("### Summary")

#             st.write(
#                 summary.get("summary", "Not available")
#             )

#             st.markdown("### Reported Findings")

#             st.json(
#                 summary.get("reported_findings", {})
#             )

#             st.markdown("### Flagged Values")

#             st.json(
#                 summary.get(
#                     "abnormal_or_flagged_values", {}
#                 )
#             )

#             st.markdown("### Missing Information")

#             st.json(
#                 summary.get("missing_information", {})
#             )

#             st.markdown("### Limitations")

#             st.json(
#                 summary.get("limitations", {})
#             )

#     # ========================================================
#     # TAB 3 - ASK QUESTIONS
#     # ========================================================

#     with tab3:

#         st.subheader(
#             "Ask Questions About Your Medical Report"
#         )

#         question = st.text_input(
#             "Enter your question",
#             placeholder=(
#                 "What is the reported hemoglobin value?"
#             )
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
#                                     st.session_state.report_text,
#                                 "question": question
#                             },
#                             timeout=240
#                         )

#                         response.raise_for_status()

#                         result = response.json()

#                         st.session_state.chat_history.append(
#                             {
#                                 "question": question,
#                                 "answer": result.get(
#                                     "answer",
#                                     "No answer returned."
#                                 ),
#                                 "evidence": result.get(
#                                     "supporting_evidence"
#                                 )
#                             }
#                         )

#                 except requests.RequestException as exc:

#                     st.error(
#                         f"Question failed: {exc}"
#                     )

#         for item in reversed(
#             st.session_state.chat_history
#         ):

#             st.markdown(
#                 f"**Question:** {item['question']}"
#             )

#             st.write(item["answer"])

#             st.caption(
#                 "Supporting evidence from the report:"
#             )

#             if item["evidence"] is not None:
#                 st.json(item["evidence"])
#             else:
#                 st.info(
#                     "Supporting evidence was not returned. "
#                     "Verify the answer against the original report."
#                 )

#             st.divider()

#     # ========================================================
#     # TAB 4 - PATIENT-FRIENDLY EXPLANATION
#     # ========================================================

#     with tab4:

#         st.subheader(
#             "Patient-Friendly Medical Explanation"
#         )

#         if st.button("Generate Explanation"):

#             try:

#                 with st.spinner(
#                     "Generating patient-friendly explanation..."
#                 ):

#                     response = requests.post(
#                         f"{API_URL}/api/explain",
#                         json={
#                             "report_text":
#                                 st.session_state.report_text
#                         },
#                         timeout=240
#                     )

#                     response.raise_for_status()

#                     st.session_state.explanation = (
#                         response.json().get(
#                             "explanation",
#                             "No explanation returned."
#                         )
#                     )

#             except requests.RequestException as exc:

#                 st.error(
#                     f"Explanation failed: {exc}"
#                 )

#         if st.session_state.explanation:

#             st.write(
#                 st.session_state.explanation
#             )

#             st.info(
#                 "This explanation requires review and "
#                 "approval by a qualified healthcare "
#                 "professional before patient communication."
#             )

# else:

#     st.info(
#         "Upload a synthetic or authorized medical "
#         "PDF report to get started."
#     )

#     st.markdown(
#         """
#         ### Available Features

#         - 📄 Medical PDF upload and text extraction
#         - 🤖 AI-powered report summarization
#         - 💬 Question answering using report context
#         - 👨‍⚕️ Patient-friendly explanations
#         - 🔍 Reported findings and flagged values
#         """
#     )



import importlib
import sys
from pathlib import Path

import streamlit as st
import requests
# Project root: D:\HRIS
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Import backend configuration after adding the project root to sys.path.
backend_config = importlib.import_module("backend.config")

# from backend.config import settings

API_URL = str(backend_config.settings.backend_url).rstrip("/")

st.set_page_config(
    page_title="Healthcare Report Intelligence",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 Healthcare Report Intelligence")
st.caption(
    "AI-assisted medical document summarization "
    "and question answering"
)

st.warning(
    "For clinician-reviewed decision support only. "
    "Not intended for autonomous diagnosis or treatment."
)

if "report_text" not in st.session_state:
    st.session_state.report_text = ""

if "summary" not in st.session_state:
    st.session_state.summary = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Sidebar
with st.sidebar:
    st.header("Document Upload")

    uploaded_file = st.file_uploader(
        "Upload medical PDF",
        type=["pdf"]
    )

    if st.button(
        "Process Report",
        use_container_width=True
    ):

        if uploaded_file is None:
            st.error("Please upload a PDF.")

        else:
            try:
                with st.spinner(
                    "Extracting report text..."
                ):

                    response = requests.post(
                        f"{API_URL}/api/upload",
                        files={
                            "file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                "application/pdf"
                            )
                        },
                        timeout=60
                    )

                    response.raise_for_status()

                    data = response.json()

                    st.session_state.report_text = (
                        data["report_text"]
                    )

                    st.session_state.summary = None
                    st.session_state.chat_history = []

                    st.success(
                        "Report processed successfully."
                    )

            except requests.RequestException as exc:
                st.error(
                    f"Upload failed: {exc}"
                )

if st.session_state.report_text:

    st.success(
        f"Report loaded: "
        f"{len(st.session_state.report_text)} characters"
    )

    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "Report Summary",
    "Ask Questions",
    "Patient Explanation",
    "Agentic AI",
    "MCP Tools",
    "Other",
    "Evaluation Dashboard",
])

    

    with tab1:
        st.subheader("Extracted Report")

        st.text_area(
            "Document content",
            st.session_state.report_text,
            height=350
        )

    with tab2:
        st.subheader("Medical Report Summary")

        if st.button("Generate Summary"):

            try:
                with st.spinner(
                    "Generating summary with Llama 3.2..."
                ):

                    response = requests.post(
                        f"{API_URL}/api/summarize",
                        json={
                            "report_text":
                            st.session_state.report_text
                        },
                        timeout=240
                    )

                    response.raise_for_status()

                    st.session_state.summary = (
                        response.json()
                    )

            except requests.RequestException as exc:
                st.error(f"Summary failed: {exc}")

        if st.session_state.summary:

            summary = st.session_state.summary

            st.markdown("### Summary")
            st.write(summary["summary"])

            st.markdown("### Reported Findings")
            st.json(summary["reported_findings"])

            st.markdown("### Flagged Values")
            st.json(
                summary["abnormal_or_flagged_values"]
            )

            st.markdown("### Missing Information")
            st.json(summary["missing_information"])

            st.markdown("### Limitations")
            st.json(summary["limitations"])

    with tab3:
        st.subheader("Ask Questions About Your Report")

        question = st.text_input(
            "Enter your question",
            placeholder="What is the reported hemoglobin value?"
        )

        if st.button("Ask AI"):

            if not question.strip():
                st.warning("Enter a question.")

            else:
                try:
                    with st.spinner(
                        "Analyzing report context..."
                    ):

                        response = requests.post(
                            f"{API_URL}/api/ask",
                            json={
                                "report_text":
                                st.session_state.report_text,
                                "question": question
                            },
                            timeout=240
                        )

                        response.raise_for_status()

                        result = response.json()

                        st.session_state.chat_history.append(
                            {
                                "question": question,
                                "answer": result["answer"],
                                "evidence":
                                    result["supporting_evidence"],
                                "not_found": result.get("not_found", False)
                            }
                        )

                except requests.RequestException as exc:
                    st.error(f"Question failed: {exc}")

        for item in reversed(
            st.session_state.chat_history
        ):

            st.markdown(
                f"**Question:** {item['question']}"
            )

            st.write(item["answer"])

            st.caption(
    f"Not found in report: {item.get('not_found', False)}"
)

            st.write("Supporting evidence:")
            st.json(item["evidence"])

            st.divider()

    with tab4:
        st.subheader("Patient-Friendly Explanation")

        if st.button("Generate Explanation"):

            try:
                with st.spinner(
                    "Generating patient-friendly explanation..."
                ):

                    response = requests.post(
                        f"{API_URL}/api/explain",
                        json={
                            "report_text":
                            st.session_state.report_text
                        },
                        timeout=240
                    )

                    response.raise_for_status()

                    st.session_state.explanation = (
                        response.json()["explanation"]
                    )

            except requests.RequestException as exc:
                st.error(f"Explanation failed: {exc}")

        if "explanation" in st.session_state:
            st.write(st.session_state.explanation)

            st.info(
                "This explanation requires review and "
                "approval by a qualified healthcare "
                "professional before patient communication."
     
            )

    
    with tab5:

        st.subheader(
            "🤖 Autonomous Healthcare Assistant"
        )

        st.write(
            "Give the agent a task. It will plan "
            "and execute approved tools."
        )

        agent_request = st.text_area(
            "Healthcare task",
            value=(
                "Find the hemoglobin value, explain "
                "the terminology, summarize the report "
                "and prepare a patient-friendly draft."
            ),
            height=100
        )

        max_steps = st.slider(
            "Maximum agent steps",
            min_value=1,
            max_value=8,
            value=6
        )

        if st.button(
            "Run Healthcare Agent",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "Agent is planning and executing tools..."
                ):

                    response = requests.post(
                        f"{API_URL}/api/agent/run",
                        json={
                            "user_request": agent_request,
                            "report_text":
                                st.session_state.report_text,
                            "max_steps": max_steps
                        },
                        timeout=600
                    )

                    response.raise_for_status()

                    st.session_state.agent_result = (
                        response.json()
                    )

            except requests.RequestException as exc:

                st.error(
                    f"Agent execution failed: {exc}"
                )

        if "agent_result" in st.session_state:

            result = st.session_state.agent_result

            st.markdown("### Execution Status")

            st.write(result["status"])

            st.metric(
                "Agent steps",
                result["steps_executed"]
            )

            st.markdown("### Execution Trace")

            for item in result["execution_trace"]:

                st.write(
                    f"**{item['event']}** — "
                    f"{item['tool']}"
                )

                if item.get("reason"):
                    st.caption(item["reason"])

            st.markdown("### Report Evidence")

            st.json(result["report_evidence"])

            st.markdown("### Knowledge Results")

            st.json(result["knowledge_results"])

            st.markdown("### Generated Summary")

            st.json(result["summary_results"])

            st.markdown("### Patient Explanation Draft")

            draft = result.get(
                "patient_explanation_draft", ""
            )

            if draft:
                st.text_area(
                    "Review draft",
                    value=draft,
                    height=250,
                    disabled=True
                )

            task_id = result.get("task_id")

            if result.get("approval_required") and task_id:

                st.warning(
                    "Clinician approval is required. "
                    "The draft must not be shared with "
                    "the patient before review."
                )

                decision = st.radio(
                    "Clinician review decision",
                    ["pending", "approved", "rejected"],
                    key=f"decision_{task_id}"
                )

                if st.button(
                    "Submit Review Decision",
                    key=f"review_{task_id}"
                ):

                    if decision == "pending":

                        st.warning(
                            "Please select approved or rejected."
                        )

                    else:

                        try:

                            review_response = requests.post(
                                f"{API_URL}/api/agent/review/{task_id}",
                                json={
                                    "decision": decision
                                },
                                timeout=30
                            )

                            review_response.raise_for_status()

                            st.success(
                                f"Review recorded: {decision}"
                            )

                        except requests.RequestException as exc:

                            st.error(
                                f"Review failed: {exc}"
                            )

            if result.get("error"):
                st.error(result["error"])

    with tab6:
     st.subheader("Healthcare MCP Tool Explorer")

    if st.button("Discover MCP Tools"):
        try:
            response = requests.get(
                "http://127.0.0.1:8000/api/mcp/tools",
                timeout=30,
            )
            response.raise_for_status()

            tools = response.json()["tools"]
            st.session_state["mcp_tools"] = tools

        except requests.RequestException as exc:
            st.error(f"MCP discovery failed: {exc}")

    for tool in st.session_state.get("mcp_tools", []):
        st.write(f"**{tool['name']}**")
        st.caption(tool.get("description", ""))

    st.divider()

    selected_tool = st.selectbox(
        "Select MCP tool",
        [
            "healthcare_report_search",
            "healthcare_knowledge_search",
            "healthcare_report_summary",
            "healthcare_patient_explanation_draft",
        ],
    )

    query = st.text_input("Search query")
    report = st.text_area(
        "Synthetic report text",
        height=150,
    )

    if st.button("Execute MCP Tool"):
        if not report.strip() and selected_tool != "healthcare_knowledge_search":
            st.warning("Provide a report.")
        else:
            if selected_tool == "healthcare_report_search":
                arguments = {
                    "report_text": report,
                    "query": query,
                }
            elif selected_tool == "healthcare_knowledge_search":
                arguments = {"query": query}
            elif selected_tool == "healthcare_report_summary":
                arguments = {"report_text": report}
            else:
                arguments = {
                    "report_text": report,
                    "evidence": query,
                }

            try:
                response = requests.post(
                    "http://127.0.0.1:8000/api/mcp/call",
                    json={
                        "tool_name": selected_tool,
                        "arguments": arguments,
                    },
                    timeout=600,
                )
                response.raise_for_status()
                st.json(response.json())

            except requests.RequestException as exc:
                st.error(f"MCP execution failed: {exc}")                    

    with tab7:
     st.subheader("Healthcare AI Evaluation Dashboard")

    st.write(
        "Run your golden test dataset against the "
        "deterministic evaluation engine."
    )

    if st.button("Run Healthcare AI Evaluation"):
        try:
            response = requests.post(
                "http://127.0.0.1:8000/api/evaluation/run",
                timeout=120,
            )
            response.raise_for_status()

            report = response.json()["evaluation"]

            st.session_state["evaluation_report"] = report

        except requests.RequestException as exc:
            st.error(f"Evaluation failed: {exc}")

    report = st.session_state.get("evaluation_report")

    if report:
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total test cases",
            report["total_cases"],
        )

        col2.metric(
            "Passed",
            report["passed_cases"],
        )

        col3.metric(
            "Pass rate",
            f"{report['pass_rate'] * 100:.1f}%",
        )

        st.metric(
            "Average evaluation score",
            f"{report['average_score'] * 100:.1f}%",
        )

        st.subheader("Individual test results")

        for result in report["results"]:
            with st.expander(
                f"{result['id']} – {result['category']}"
            ):
                st.write(
                    "Status:",
                    "Passed" if result["passed"] else "Failed",
                )

                st.write(
                    "Overall score:",
                    result["overall_score"],
                )

                st.json(result["metrics"])
    
else:
    st.info(
        "Upload a synthetic or authorized medical "
        "PDF report to get started."
    )