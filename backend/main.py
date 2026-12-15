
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
from backend.agents.tools import (
    summarize_report as summarize_report_with_safety,
    draft_explanation,
)
from backend.services.pdf_service import (
    extract_pdf_text,
    validate_report_content
)


from uuid import uuid4

from backend.schemas import (
    AgentRequest,
    AgentReviewRequest
)

from backend.agents.orchestrator import run_agent

from backend.agents.approval import (
    save_task,
    get_task,
    review_task
)

from backend.mcp.client import (
    discover_tools,
    call_healthcare_tool,
)
from backend.schemas import MCPToolCallRequest

from backend.evaluation.dataset import load_dataset
from backend.evaluation.runner import (
    evaluate_case,
    evaluate_dataset,
)
from backend.schemas import EvaluationCaseRequest

from backend.guardrails.schemas import SafetyRequest
from backend.guardrails.service import (
    approve_ai_response,
    run_safety_checks,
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
        result = summarize_report_with_safety(
            request.report_text
        )

        if result["status"] == "blocked_or_review":
            return result

        validated = SummaryResponse.model_validate(
            result["summary"]
        )
        return {
            **validated.model_dump(),
            "status": result["status"],
            "safety": result["safety"],
            "evaluation": result["evaluation"],
            "disclaimer": result["disclaimer"],
        }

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

        validated = QuestionResponse.model_validate(result)
        approval = approve_ai_response(
            user_input=request.question,
            generated_output=validated.answer,
            source_ids=[],
        )
        if approval["status"] == "blocked_or_review":
            return approval

        return {
            **validated.model_dump(),
            "status": approval["status"],
            "safety": approval["safety"],
            "evaluation": approval["evaluation"],
            "disclaimer": approval["disclaimer"],
        }

    except (ValueError, RuntimeError):
        logger.exception("Question answering failed")
        raise HTTPException(
            status_code=503,
            detail="Unable to process the question"
        )


@app.post("/api/explain")
def explain_report(request: TextRequest):

    try:
        result = draft_explanation(
            report_text=request.report_text,
            observations=[],
        )

        if result["status"] == "blocked_or_review":
            return result

        return {
            "explanation": result["draft"],
            "status": result["status"],
            "review_status": result["review_status"],
            "safety": result["safety"],
            "evaluation": result["evaluation"],
            "disclaimer": result["disclaimer"],
        }

    except RuntimeError:
        logger.exception("Explanation generation failed")
        raise HTTPException(
            status_code=503,
            detail="AI service is currently unavailable"
        )


@app.post("/api/agent/run")
def run_healthcare_agent(request: AgentRequest):

    task_id = str(uuid4())

    try:

        result = run_agent(
            task_id=task_id,
            user_request=request.user_request,
            report_text=request.report_text,
            max_steps=request.max_steps
        )

        status = result["status"]

        if status != "failed":

            save_task(
                task_id=task_id,
                user_request=request.user_request,
                explanation_draft=result.get(
                    "patient_explanation_draft", ""
                ),
                status=(
                    "pending_review"
                    if result.get("approval_required")
                    else "completed"
                )
            )

        return result

    except Exception:

        logger.exception("Agent execution failed")

        raise HTTPException(
            status_code=503,
            detail="Healthcare agent execution failed"
        )

@app.get("/api/agent/task/{task_id}")
def get_agent_task(task_id: str):

    task = get_task(task_id)

    if not task:

        raise HTTPException(
            status_code=404,
            detail="Agent task not found"
        )

    return task

@app.post("/api/agent/review/{task_id}")
def review_agent_task(
    task_id: str,
    request: AgentReviewRequest
):

    task = get_task(task_id)

    if not task:

        raise HTTPException(
            status_code=404,
            detail="Agent task not found"
        )

    updated = review_task(
        task_id,
        request.decision
    )

    if not updated:

        raise HTTPException(
            status_code=409,
            detail="Task has already been reviewed or is not awaiting review"
        )

    return {
        "task_id": task_id,
        "status": request.decision,
        "message": "Review decision recorded"
    }

@app.get("/api/mcp/tools")
async def get_mcp_tools():
    try:
        tools = await discover_tools()

        return {
            "status": "success",
            "tools": tools,
        }

    except Exception:
        logger.exception("MCP tool discovery failed")
        raise HTTPException(
            status_code=503,
            detail="MCP service unavailable",
        )

@app.post("/api/mcp/call")
async def execute_mcp_tool(request: MCPToolCallRequest):
    try:
        result = await call_healthcare_tool(
            request.tool_name,
            request.arguments,
        )

        return {
            "status": "success",
            "tool": request.tool_name,
            "result": result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        logger.exception("MCP tool execution failed")
        raise HTTPException(
            status_code=503,
            detail="MCP tool execution failed",
        )

@app.get("/api/evaluation/dataset")
async def get_evaluation_dataset():
    try:
        dataset = load_dataset()

        return {
            "status": "success",
            "total_cases": len(dataset),
            "dataset": dataset,
        }

    except Exception:
        logger.exception("Evaluation dataset loading failed")
        raise HTTPException(
            status_code=500,
            detail="Could not load evaluation dataset",
        )


@app.post("/api/evaluation/run")
async def run_evaluation():
    try:
        dataset = load_dataset()
        report = evaluate_dataset(dataset)

        return {
            "status": "success",
            "evaluation": report,
        }

    except Exception:
        logger.exception("Evaluation execution failed")
        raise HTTPException(
            status_code=500,
            detail="Evaluation execution failed",
        )


@app.post("/api/evaluation/single")
async def evaluate_single_case(
    request: EvaluationCaseRequest,
):
    try:
        result = evaluate_case(
            request.model_dump()
        )

        return {
            "status": "success",
            "result": result,
        }

    except Exception:
        logger.exception("Single-case evaluation failed")
        raise HTTPException(
            status_code=500,
            detail="Single-case evaluation failed",
        )

@app.post("/api/guardrails/check")
def check_healthcare_safety(request: SafetyRequest):
    try:
        result = run_safety_checks(
            user_input=request.user_input,
            ai_output=request.ai_output,
            source_ids=request.source_ids,
            cited_source_ids=request.cited_source_ids,
            tool_name=request.tool_name,
            tool_arguments=request.tool_arguments,
        )
        return result

    except Exception:
        logger.exception("Safety gateway check failed")
        raise HTTPException(
            status_code=500,
            detail="Safety gateway could not complete the check.",
        )


@app.post("/api/guardrails/input")
def check_input_only(request: SafetyRequest):
    result = run_safety_checks(user_input=request.user_input)

    return {
        "allowed": result["checks"]["input"],
        "decision": result["decision"],
        "reasons": result["reasons"],
    }