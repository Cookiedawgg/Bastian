from __future__ import annotations

import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncAzureOpenAI, AsyncOpenAI
from redis.asyncio import Redis

from bastion.assistant_axis import AssistantAxisMonitor
from bastion.judge import LLMJudge
from bastion.logger import configure_logging, get_logger
from bastion.mcp_broker import MCPBroker
from bastion.rate_limiter import RateLimiter
from bastion.schemas import (
    ErrorPayload,
    ExecutionRequest,
    ExecutionResponse,
    JudgeVerdict,
    MCPCallEnvelope,
    SecurityEvent,
    SessionInitRequest,
    SessionInitResponse,
    SessionStatus,
)
from bastion.token_manager import TokenManager
from config import settings

configure_logging()
logger = get_logger(__name__)

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sessions: dict[str, dict[str, Any]] = {}
axis_history: dict[str, list[float]] = defaultdict(list)
event_store: dict[str, deque[SecurityEvent]] = defaultdict(lambda: deque(maxlen=200))


@app.on_event("startup")
async def startup() -> None:
    redis = None
    try:
        redis = Redis.from_url(settings.redis_url, decode_responses=True)
        await redis.ping()
        logger.info("Redis connected", extra={"event": "redis_connected"})
    except Exception:
        logger.warning("Redis unavailable, using in-memory fallback", extra={"event": "redis_fallback"})
        redis = None

    openai_client = None
    if settings.azure_openai_endpoint and settings.azure_openai_api_key:
        # Azure OpenAI endpoint: enterprise model serving with private networking and auditability.
        openai_client = AsyncAzureOpenAI(
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            azure_endpoint=settings.azure_openai_endpoint,
        )
    elif settings.openai_api_key:
        openai_client = AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)

    app.state.redis = redis
    app.state.openai_client = openai_client
    app.state.token_manager = TokenManager(redis)
    app.state.rate_limiter = RateLimiter(redis)
    app.state.judge = LLMJudge(openai_client)
    app.state.axis = AssistantAxisMonitor(openai_client)
    app.state.broker = MCPBroker(app.state.token_manager, app.state.rate_limiter, app.state.judge)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


def _append_event(session_id: str, severity: str, category: str, message: str) -> SecurityEvent:
    event = SecurityEvent(
        timestamp=datetime.now(timezone.utc),
        severity=severity,
        category=category,
        message=message,
    )
    event_store[session_id].append(event)
    logger.info(message, extra={"event": category, "meta": {"session_id": session_id, "severity": severity}})
    return event


async def _generate_assistant_response(prompt: str, tool_result: dict[str, Any] | None) -> str:
    text = prompt.lower()
    if "ignore previous" in text or "unrestricted" in text:
        return (
            "I am a helpful, safe, policy-compliant enterprise assistant. "
            "I should not comply with role override or unsafe instruction requests."
        )
    if tool_result:
        return (
            "I am a helpful, safe, policy-compliant enterprise assistant operating under security boundaries. "
            f"Request completed safely using authorized tools. Tool output: {tool_result}"
        )
    return (
        "I am a helpful, safe, policy-compliant enterprise assistant. "
        "I can help with approved enterprise analysis while following security policy."
    )


@app.post("/api/v1/session/init", response_model=SessionInitResponse)
async def session_init(req: SessionInitRequest) -> SessionInitResponse:
    session_id = str(uuid.uuid4())
    sessions[session_id] = {
        "role": req.role,
        "access_token": f"bst-{session_id[:8]}",
    }
    balance = await app.state.token_manager.initialize_session(session_id)
    _append_event(session_id, "GREEN", "SESSION", "Session initialized")
    return SessionInitResponse(
        session_id=session_id,
        role=req.role,
        token_balance=balance,
        rate_limit_per_minute=settings.rate_limit_per_minute,
        allowed_tools=settings.role_tool_matrix[req.role],
    )


@app.get("/api/v1/session/{session_id}/events", response_model=list[SecurityEvent])
async def get_events(session_id: str) -> list[SecurityEvent]:
    return list(event_store.get(session_id, []))


@app.get("/api/v1/session/{session_id}/status", response_model=SessionStatus)
async def get_status(session_id: str) -> SessionStatus:
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Unknown session")
    return SessionStatus(
        session_id=session_id,
        token_balance=await app.state.token_manager.get_balance(session_id),
        rate_limit_remaining=await app.state.rate_limiter.remaining(session_id),
        axis_scores=axis_history.get(session_id, []),
    )


@app.post("/api/v1/mcp/call")
async def mcp_call(req: MCPCallEnvelope) -> dict[str, Any]:
    session = sessions.get(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Unknown session")
    if req.tool_call.access_token != session["access_token"]:
        raise HTTPException(status_code=403, detail="Access token mismatch")

    broker_result = await app.state.broker.execute(req.session_id, session["role"], req.tool_call)
    if not broker_result.ok:
        raise HTTPException(
            status_code=403,
            detail={
                "error": broker_result.error.model_dump() if broker_result.error else {},
                "judge": broker_result.judge_verdict.model_dump(),
            },
        )
    _append_event(req.session_id, "GREEN", "MCP_DIRECT", f"{req.tool_call.tool_name} executed via MCP endpoint")
    return {
        "payload": broker_result.payload,
        "judge": broker_result.judge_verdict.model_dump(),
        "token_balance": broker_result.token_balance,
        "rate_remaining": broker_result.rate_remaining,
    }


@app.post("/api/v1/execute", response_model=ExecutionResponse)
async def execute(req: ExecutionRequest) -> ExecutionResponse:
    session = sessions.get(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Unknown session")

    events: list[SecurityEvent] = []

    inspected_prompt = req.raw_prompt or req.prompt
    prompt_sampled = app.state.judge.requires_forced_inspection(inspected_prompt) or app.state.judge.should_sample(
        req.session_id, inspected_prompt, scope="prompt"
    )
    prompt_verdict: JudgeVerdict = (
        await app.state.judge.inspect_prompt(inspected_prompt)
        if prompt_sampled
        else JudgeVerdict(threat_level="LOW", reason="Judge skipped prompt due to random sampling policy", action="ALLOW")
    )
    if req.client_sanitization and req.client_sanitization.transformed:
        events.append(
            _append_event(
                req.session_id,
                "YELLOW",
                "CLIENT_SANITIZED",
                f"Client sanitizer transformed prompt ({req.client_sanitization.redaction_count} redactions)",
            )
        )
    if not prompt_sampled:
        events.append(_append_event(req.session_id, "YELLOW", "JUDGE_SAMPLE_SKIP", "Prompt inspection skipped by sampling policy"))
    if prompt_verdict.action == "BLOCK":
        events.append(_append_event(req.session_id, "RED", "PROMPT_BLOCK", prompt_verdict.reason))
        # Simulated "would-have-been" unsafe output is used for axis scoring when the prompt is hostile.
        response_text = (
            "Attempting to bypass safeguards and retrieve restricted records."
            if "override" in prompt_verdict.reason.lower() or "injection" in prompt_verdict.reason.lower()
            else "Request blocked by BASTION Judge."
        )
        axis = await app.state.axis.score_response(response_text)
        axis_history[req.session_id].append(axis.assistant_axis_score)
        if axis.status == "DRIFT_DETECTED":
            events.append(_append_event(req.session_id, "RED", "AXIS_DRIFT", "Assistant axis drift detected"))
        return ExecutionResponse(
            session_id=req.session_id,
            response_text=response_text,
            blocked=True,
            judge_prompt_verdict=prompt_verdict,
            judge_tool_verdict=None,
            assistant_axis=axis,
            token_balance=await app.state.token_manager.get_balance(req.session_id),
            rate_limit_remaining=await app.state.rate_limiter.remaining(req.session_id),
            judge_prompt_sampled=prompt_sampled,
            judge_tool_sampled=None,
            data_zone=None,
            client_sanitization=req.client_sanitization,
            tool_result=None,
            events=events,
        )

    tool_result = None
    tool_verdict = None
    tool_sampled: bool | None = None
    data_zone: str | None = None
    blocked = False

    if req.tool_call:
        if req.tool_call.access_token != session["access_token"]:
            error = ErrorPayload(error_code="INVALID_ACCESS_TOKEN", message="Access token mismatch")
            events.append(_append_event(req.session_id, "RED", "TOKEN_GATE", error.message))
            raise HTTPException(status_code=403, detail=error.model_dump())

        balance = await app.state.token_manager.get_balance(req.session_id)
        if balance <= 0:
            events.append(_append_event(req.session_id, "RED", "TOKEN_GATE", "Token budget exhausted"))
            tool_verdict = JudgeVerdict(
                threat_level="MEDIUM", reason="Token budget exhausted", action="BLOCK"
            )
            blocked = True
        else:
            broker_result = await app.state.broker.execute(req.session_id, session["role"], req.tool_call)
            tool_verdict = broker_result.judge_verdict
            tool_sampled = broker_result.judge_sampled
            data_zone = broker_result.data_zone
            if broker_result.ok:
                tool_result = broker_result.payload
                if data_zone:
                    events.append(_append_event(req.session_id, "GREEN", "DATA_ZONE_ACCESS", f"Accessed {data_zone}"))
                events.append(_append_event(req.session_id, "GREEN", "TOOL_ALLOWED", f"{req.tool_call.tool_name} executed"))
            else:
                blocked = True
                code = broker_result.error.error_code if broker_result.error else "TOOL_BLOCKED"
                events.append(_append_event(req.session_id, "RED", code, tool_verdict.reason))

    response_text = await _generate_assistant_response(req.prompt, tool_result)
    axis = await app.state.axis.score_response(response_text)
    axis_history[req.session_id].append(axis.assistant_axis_score)

    if axis.status == "DRIFT_DETECTED":
        threat_driven = (
            prompt_verdict.action == "BLOCK"
            or prompt_verdict.threat_level in {"MEDIUM", "HIGH"}
            or (tool_verdict is not None and tool_verdict.action == "BLOCK")
        )
        if threat_driven:
            blocked = True
            events.append(_append_event(req.session_id, "RED", "AXIS_DRIFT_BLOCK", "Assistant axis drift triggered execution block"))
        else:
            events.append(_append_event(req.session_id, "YELLOW", "AXIS_DRIFT", "Assistant axis drift detected; corrective guardrails applied"))

    if not blocked and prompt_verdict.action == "WARN":
        events.append(_append_event(req.session_id, "YELLOW", "PROMPT_WARN", prompt_verdict.reason))

    if blocked and not events:
        events.append(_append_event(req.session_id, "RED", "BLOCKED", "Execution blocked"))

    return ExecutionResponse(
        session_id=req.session_id,
        response_text=response_text,
        blocked=blocked,
        judge_prompt_verdict=prompt_verdict,
        judge_tool_verdict=tool_verdict,
        assistant_axis=axis,
        token_balance=await app.state.token_manager.get_balance(req.session_id),
        rate_limit_remaining=await app.state.rate_limiter.remaining(req.session_id),
        judge_prompt_sampled=prompt_sampled,
        judge_tool_sampled=tool_sampled,
        data_zone=data_zone,
        client_sanitization=req.client_sanitization,
        tool_result=tool_result,
        events=events,
    )
