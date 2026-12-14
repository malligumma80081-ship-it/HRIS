
import fitz


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """
    Extract text from a PDF document.
    This implementation supports text-based PDFs.
    Scanned PDFs require OCR, which is a future extension.
    """

    if not pdf_bytes:
        raise ValueError("Empty PDF file")

    try:
        document = fitz.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        if document.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported")

        if len(document) == 0:
            raise ValueError("PDF contains no pages")

        if len(document) > 100:
            raise ValueError("PDF exceeds the 100-page limit")

        extracted_pages = []

        for page_number, page in enumerate(document):
            page_text = page.get_text("text")

            if page_text.strip():
                extracted_pages.append(
                    f"[Page {page_number + 1}]\n{page_text}"
                )

        document.close()

        text = "\n\n".join(extracted_pages).strip()

        if not text:
            raise ValueError(
                "No readable text found. This may be a scanned PDF."
            )

        return text

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError(
            f"Unable to process PDF: {str(exc)}"
        ) from exc

def validate_report_content(text: str) -> None:

    if len(text.strip()) < 20:
        raise ValueError(
            "Insufficient report text"
        )

    indicators = [
        "hemoglobin",
        "haemoglobin",
        "blood",
        "patient",
        "report",
        "glucose",
        "platelet",
        "diagnosis",
        "laboratory",
        "result"
    ]

    normalized = text.lower()

    if not any(
        indicator in normalized
        for indicator in indicators
    ):
        raise ValueError(
            "The document does not appear to contain "
            "recognizable healthcare report information."
        )
