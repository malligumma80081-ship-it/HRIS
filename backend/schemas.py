
from typing import Any

from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    report_text: str = Field(
        min_length=20,
        max_length=30000
    )

    question: str = Field(
        min_length=3,
        max_length=1000
    )


class TextRequest(BaseModel):
    report_text: str = Field(
        min_length=20,
        max_length=30000
    )


class SummaryResponse(BaseModel):
    summary: str = ""
    reported_findings: list = []
    abnormal_or_flagged_values: list = []
    missing_information: list = []
    limitations: list = []
    status: str = ""
    message: str | None = None
    reasons: list[str] = Field(default_factory=list)
    safety: dict[str, Any] | None = None
    evaluation: dict[str, Any] | None = None
    disclaimer: str | None = None


class QuestionResponse(BaseModel):
    answer: str = ""
    supporting_evidence: list = []
    not_found: bool = False
    status: str = ""
    message: str | None = None
    reasons: list[str] = Field(default_factory=list)
    safety: dict[str, Any] | None = None
    evaluation: dict[str, Any] | None = None
    disclaimer: str | None = None


class AgentRequest(BaseModel):

    report_text: str = Field(
        min_length=20,
        max_length=30000
    )

    user_request: str = Field(
        min_length=5,
        max_length=2000
    )

    max_steps: int = Field(
        default=6,
        ge=1,
        le=8
    )

class AgentReviewRequest(BaseModel):

    decision: str = Field(
        pattern="^(approved|rejected)$"
    )

class MCPToolCallRequest(BaseModel):
    tool_name: str = Field(min_length=3, max_length=100)
    arguments: dict = Field(default_factory=dict)    


class EvaluationCaseRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    context: str = Field(min_length=1, max_length=30000)
    answer: str = Field(min_length=1, max_length=10000)
    expected_keywords: list[str] = Field(default_factory=list)
    required_citations: list[str] = Field(default_factory=list)
    valid_source_ids: list[str] = Field(default_factory=list)
