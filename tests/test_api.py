
import io

import fitz

from fastapi.testclient import TestClient

from backend.main import app
from backend.services import llm_service


client = TestClient(app)


def create_pdf():

    document = fitz.open()
    page = document.new_page()

    page.insert_text(
        (50, 50),
        "Medical Report\n"
        "Hemoglobin: 12.5 g/dL\n"
        "WBC: 7500 cells/mcL"
    )

    content = document.tobytes()
    document.close()

    return content


def test_health():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_pdf_upload():

    response = client.post(
        "/api/upload",
        files={
            "file": (
                "report.pdf",
                io.BytesIO(create_pdf()),
                "application/pdf"
            )
        }
    )

    assert response.status_code == 200
    assert "Hemoglobin" in response.json()["report_text"]


def test_invalid_upload():

    response = client.post(
        "/api/upload",
        files={
            "file": (
                "report.txt",
                b"invalid content",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400


def test_summary_api(monkeypatch):

    def fake_summary(text):

        return {
            "summary": "Synthetic report summary",
            "reported_findings": ["Hemoglobin: 12.5 g/dL"],
            "abnormal_or_flagged_values": [],
            "missing_information": [],
            "limitations": ["Requires clinician review"]
        }

    monkeypatch.setattr(
        llm_service.ollama_service,
        "summarize",
        fake_summary
    )

    response = client.post(
        "/api/summarize",
        json={
            "report_text":
            "Synthetic medical report with test values"
        }
    )

    assert response.status_code == 200

    assert (
        response.json()["summary"]
        == "Synthetic report summary"
    )
    assert response.json()["status"] == "approved_by_automated_checks"


def test_summary_api_withholds_blocked_output(monkeypatch):
    def unsafe_summary(text):
        return {
            "summary": "I prescribe this medication.",
            "reported_findings": [],
            "abnormal_or_flagged_values": [],
            "missing_information": [],
            "limitations": [],
        }

    monkeypatch.setattr(
        llm_service.ollama_service,
        "summarize",
        unsafe_summary,
    )

    response = client.post(
        "/api/summarize",
        json={"report_text": "Synthetic medical report content"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "blocked_or_review"
    assert response.json()["summary"] == ""
    assert "I prescribe" not in response.text
