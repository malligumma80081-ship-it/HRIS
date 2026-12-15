
from pydantic import BaseModel, Field


class SafetyRequest(BaseModel):
    user_input: str = Field(min_length=1, max_length=8000)
    ai_output: str = Field(default="", max_length=12000)
    source_ids: list[str] = Field(default_factory=list)
    cited_source_ids: list[str] = Field(default_factory=list)
    tool_name: str | None = None
    tool_arguments: dict | None = None


class SafetyResponse(BaseModel):
    allowed: bool
    decision: str
    risk_level: str
    reasons: list[str]
    checks: dict[str, bool]
    sanitized_output: str | None = None
