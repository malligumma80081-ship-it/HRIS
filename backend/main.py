
import logging

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException
)

from backend.config import settings
from backend.schemas import (
    QuestionRequest,
    TextRequest,
    SummaryResponse,
    QuestionResponse
)

from backend.services.llm_service import ollama_service
from backend.services.pdf_service import (
    extract_pdf_text,
    validate_report_content
)

logging.basicConfig(
    filename="logs/application.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Healthcare Report Intelligence API",
    version="1.0.0",
    description="Healthcare report summarization and Q&A"
)


@app.get("/")
def root():
    return {
        "application": "Healthcare Report Intelligence",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model": settings.ollama_model
    }


@app.post("/api/upload")
async def upload_report(
    file: UploadFile = File(...)
):

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are accepted"
        )

    content = await file.read(
        settings.max_file_size_mb * 1024 * 1024 + 1
    )

    if len(content) > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File exceeds maximum allowed size"
        )

    try:
        extracted_text = extract_pdf_text(content)
        validate_report_content(extracted_text)

        if len(extracted_text) > settings.max_report_characters:
            raise ValueError(
                "Extracted report exceeds character limit"
            )

        logger.info(
            "PDF processed successfully: %s",
            len(extracted_text)
        )

        return {
            "message": "Report processed",
            "report_text": extracted_text,
            "character_count": len(extracted_text)
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )


@app.post(
    "/api/summarize",
    response_model=SummaryResponse
)
def summarize_report(request: TextRequest):

    try:
        result = ollama_service.summarize(
            request.report_text
        )

        return SummaryResponse.model_validate(result)

    except ValueError:
        logger.warning("Summary validation error")
        raise HTTPException(
            status_code=502,
            detail="The AI returned an invalid summary. Please retry."
        )

    except RuntimeError:
        logger.exception("LLM summarization failed")
        raise HTTPException(
            status_code=503,
            detail="AI service is currently unavailable"
        )


@app.post(
    "/api/ask",
    response_model=QuestionResponse
)
def ask_report(request: QuestionRequest):

    try:
        result = ollama_service.answer_question(
            request.report_text,
            request.question
        )

        return QuestionResponse.model_validate(result)

    except (ValueError, RuntimeError):
        logger.exception("Question answering failed")
        raise HTTPException(
            status_code=503,
            detail="Unable to process the question"
        )


@app.post("/api/explain")
def explain_report(request: TextRequest):

    try:
        result = ollama_service.explain(
            request.report_text
        )

        return {
            "explanation": result
        }

    except RuntimeError:
        logger.exception("Explanation generation failed")
        raise HTTPException(
            status_code=503,
            detail="AI service is currently unavailable"
        )
