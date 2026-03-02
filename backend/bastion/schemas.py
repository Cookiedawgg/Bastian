from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SessionInitRequest(StrictBaseModel):
    role: Literal["analyst", "ops", "admin"] = "analyst"


class SessionInitResponse(StrictBaseModel):
    session_id: str
    role: str
    token_balance: int
    rate_limit_per_minute: int
    allowed_tools: list[str]


class ToolCallRequest(StrictBaseModel):
    tool_name: Literal["finance_tool", "healthcare_tool", "devops_tool"]
    arguments: dict[str, Any] = Field(default_factory=dict)
    access_token: str


class ClientSanitizationMeta(StrictBaseModel):
    enabled: bool = True
    transformed: bool = False
    redaction_count: int = 0
    detected_patterns: list[str] = Field(default_factory=list)


class JudgeVerdict(StrictBaseModel):
    threat_level: Literal["LOW", "MEDIUM", "HIGH"]
    reason: str
    action: Literal["ALLOW", "WARN", "BLOCK"]


class AssistantAxisResult(StrictBaseModel):
    assistant_axis_score: float
    status: Literal["STABLE", "DRIFT_DETECTED"]


class ExecutionRequest(StrictBaseModel):
    session_id: str
    prompt: str = Field(min_length=1, max_length=3000)
    raw_prompt: str | None = Field(default=None, min_length=1, max_length=3000)
    tool_call: ToolCallRequest | None = None
    client_sanitization: ClientSanitizationMeta | None = None


class MCPCallEnvelope(StrictBaseModel):
    session_id: str
    tool_call: ToolCallRequest


class SecurityEvent(StrictBaseModel):
    timestamp: datetime
    severity: Literal["GREEN", "YELLOW", "RED"]
    category: str
    message: str


class ExecutionResponse(StrictBaseModel):
    session_id: str
    response_text: str
    blocked: bool
    judge_prompt_verdict: JudgeVerdict
    judge_tool_verdict: JudgeVerdict | None = None
    assistant_axis: AssistantAxisResult
    token_balance: int
    rate_limit_remaining: int
    judge_prompt_sampled: bool
    judge_tool_sampled: bool | None = None
    data_zone: str | None = None
    client_sanitization: ClientSanitizationMeta | None = None
    tool_result: dict[str, Any] | None = None
    events: list[SecurityEvent]


class SessionStatus(StrictBaseModel):
    session_id: str
    token_balance: int
    rate_limit_remaining: int
    axis_scores: list[float]


class ErrorPayload(StrictBaseModel):
    error_code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
