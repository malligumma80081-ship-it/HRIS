
import fitz
import pytest

from backend.services.pdf_service import (
    extract_pdf_text,
    validate_report_content
)


def create_test_pdf():

    document = fitz.open()

    page = document.new_page()

    page.insert_text(
        (50, 50),
        "Medical Report\nHemoglobin: 12.5 g/dL"
    )

    pdf_bytes = document.tobytes()

    document.close()

    return pdf_bytes


def test_pdf_text_extraction():

    pdf_bytes = create_test_pdf()

    result = extract_pdf_text(pdf_bytes)

    assert "Hemoglobin" in result
    assert "12.5" in result
    assert "[Page 1]" in result


def test_empty_pdf():

    with pytest.raises(ValueError):
        extract_pdf_text(b"")


def test_report_validation():

    validate_report_content(
        "Medical report: Hemoglobin 12.5 g/dL"
    )


def test_invalid_report():

    with pytest.raises(ValueError):
        validate_report_content(
            "This is a shopping invoice."
        )
