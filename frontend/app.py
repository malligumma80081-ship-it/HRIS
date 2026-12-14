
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

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Report",
            "AI Summary",
            "Ask Questions",
            "Patient Explanation"
        ]
    )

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

else:
    st.info(
        "Upload a synthetic or authorized medical "
        "PDF report to get started."
    )