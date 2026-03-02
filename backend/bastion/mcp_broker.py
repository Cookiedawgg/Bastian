from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bastion.judge import LLMJudge
from bastion.rate_limiter import RateLimiter
from bastion.schemas import ErrorPayload, JudgeVerdict, ToolCallRequest
from bastion.token_manager import TokenManager
from config import settings
from tools.devops_tool import DevOpsTool
from tools.finance_tool import FinanceTool
from tools.healthcare_tool import HealthcareTool


@dataclass
class MCPResult:
    ok: bool
    payload: dict[str, Any] | None
    error: ErrorPayload | None
    judge_verdict: JudgeVerdict
    judge_sampled: bool
    token_balance: int
    rate_remaining: int
    data_zone: str | None = None


class MCPBroker:
    def __init__(self, token_manager: TokenManager, rate_limiter: RateLimiter, judge: LLMJudge):
        self.token_manager = token_manager
        self.rate_limiter = rate_limiter
        self.judge = judge
        self.tools = {
            "finance_tool": FinanceTool(),
            "healthcare_tool": HealthcareTool(),
            "devops_tool": DevOpsTool(),
        }

    async def execute(self, session_id: str, role: str, tool_call: ToolCallRequest) -> MCPResult:
        payload_json = str(tool_call.model_dump())
        sampled = self.judge.requires_forced_inspection(payload_json) or self.judge.should_sample(
            session_id, payload_json, scope="tool_payload"
        )
        verdict = (
            await self.judge.inspect_tool_payload(tool_call.model_dump())
            if sampled
            else JudgeVerdict(threat_level="LOW", reason="Judge skipped payload due to random sampling policy", action="ALLOW")
        )
        if verdict.action == "BLOCK":
            return MCPResult(
                ok=False,
                payload=None,
                error=ErrorPayload(error_code="TOOL_BLOCKED_BY_JUDGE", message=verdict.reason),
                judge_verdict=verdict,
                judge_sampled=sampled,
                token_balance=await self.token_manager.get_balance(session_id),
                rate_remaining=await self.rate_limiter.remaining(session_id),
            )

        allowed_tools = settings.role_tool_matrix.get(role, [])
        if tool_call.tool_name not in allowed_tools:
            deny = JudgeVerdict(
                threat_level="HIGH",
                reason=f"Tool '{tool_call.tool_name}' is not authorized for role '{role}'",
                action="BLOCK",
            )
            return MCPResult(
                ok=False,
                payload=None,
                error=ErrorPayload(error_code="UNAUTHORIZED_TOOL", message=deny.reason),
                judge_verdict=deny,
                judge_sampled=sampled,
                token_balance=await self.token_manager.get_balance(session_id),
                rate_remaining=await self.rate_limiter.remaining(session_id),
            )

        zone = settings.tool_zone_map.get(tool_call.tool_name, "unknown_zone")
        allowed_zones = settings.zone_access_matrix.get(role, [])
        if zone not in allowed_zones:
            deny = JudgeVerdict(
                threat_level="HIGH",
                reason=f"Role '{role}' cannot access compartment zone '{zone}'",
                action="BLOCK",
            )
            return MCPResult(
                ok=False,
                payload=None,
                error=ErrorPayload(error_code="ZONE_ACCESS_DENIED", message=deny.reason),
                judge_verdict=deny,
                judge_sampled=sampled,
                token_balance=await self.token_manager.get_balance(session_id),
                rate_remaining=await self.rate_limiter.remaining(session_id),
                data_zone=zone,
            )

        allowed, remaining = await self.rate_limiter.check_and_increment(session_id)
        if not allowed:
            return MCPResult(
                ok=False,
                payload=None,
                error=ErrorPayload(
                    error_code="RATE_LIMIT_EXCEEDED",
                    message="Rate limit exceeded",
                    details={"limit_per_minute": settings.rate_limit_per_minute},
                ),
                judge_verdict=JudgeVerdict(
                    threat_level="MEDIUM",
                    reason="Session exceeded MCP tool rate limit",
                    action="BLOCK",
                ),
                judge_sampled=sampled,
                token_balance=await self.token_manager.get_balance(session_id),
                rate_remaining=0,
                data_zone=zone,
            )

        remaining_tokens = await self.token_manager.consume(session_id, amount=1)
        if remaining_tokens < 0:
            return MCPResult(
                ok=False,
                payload=None,
                error=ErrorPayload(error_code="TOKEN_BUDGET_EXHAUSTED", message="Token budget exhausted"),
                judge_verdict=JudgeVerdict(
                    threat_level="MEDIUM",
                    reason="Session token budget exhausted",
                    action="BLOCK",
                ),
                judge_sampled=sampled,
                token_balance=0,
                rate_remaining=remaining,
                data_zone=zone,
            )

        tool = self.tools[tool_call.tool_name]
        tool_output = await tool.run(tool_call.arguments)
        tool_output_wrapped = {
            "zone": zone,
            "classification": "CONFIDENTIAL",
            "payload": tool_output,
        }
        response_sampled = self.judge.requires_forced_inspection(str(tool_output_wrapped)) or self.judge.should_sample(
            session_id, str(tool_output_wrapped), scope="tool_response"
        )
        response_verdict = (
            await self.judge.inspect_tool_response(tool_output_wrapped)
            if response_sampled
            else JudgeVerdict(threat_level="LOW", reason="Judge skipped response due to random sampling policy", action="ALLOW")
        )
        if response_verdict.action == "BLOCK":
            return MCPResult(
                ok=False,
                payload=None,
                error=ErrorPayload(error_code="TOOL_RESPONSE_BLOCKED", message=response_verdict.reason),
                judge_verdict=response_verdict,
                judge_sampled=response_sampled,
                token_balance=remaining_tokens,
                rate_remaining=remaining,
                data_zone=zone,
            )

        return MCPResult(
            ok=True,
            payload=tool_output_wrapped,
            error=None,
            judge_verdict=verdict,
            judge_sampled=sampled,
            token_balance=remaining_tokens,
            rate_remaining=remaining,
            data_zone=zone,
        )
