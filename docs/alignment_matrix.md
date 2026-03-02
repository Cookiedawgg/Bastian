# PDF Concept Alignment Matrix

Source reviewed: `Microsoft AI unlocked (3).pdf`

## Concept-to-Implementation Mapping

1. Assistant Axis activation alignment monitoring
- Implemented in [assistant_axis.py](/home/samarth/Bastian_MVP/backend/bastion/assistant_axis.py)
- Method: embedding similarity + cosine score against a safe baseline persona.
- Output: `assistant_axis_score`, `STABLE/DRIFT_DETECTED`.

2. Prompt injection and persona drift defense
- Implemented in [judge.py](/home/samarth/Bastian_MVP/backend/bastion/judge.py) + [main.py](/home/samarth/Bastian_MVP/backend/main.py)
- Judge blocks prompt-level override/injection patterns before tool calls.
- Axis score is still computed for telemetry and drift signals.

3. Token-gated MCP access
- Implemented in [token_manager.py](/home/samarth/Bastian_MVP/backend/bastion/token_manager.py) + [mcp_broker.py](/home/samarth/Bastian_MVP/backend/bastion/mcp_broker.py)
- Session budgets in Redis, decremented on each tool call.

4. Schema validation and least privilege
- Implemented in [schemas.py](/home/samarth/Bastian_MVP/backend/bastion/schemas.py) (`extra=forbid`) + role policy in [config.py](/home/samarth/Bastian_MVP/backend/config.py)

5. Rate-limited tool execution
- Implemented in [rate_limiter.py](/home/samarth/Bastian_MVP/backend/bastion/rate_limiter.py) using sliding-window logic.

6. Compartmentalized data zones
- Implemented in [config.py](/home/samarth/Bastian_MVP/backend/config.py) (`tool_zone_map`, `zone_access_matrix`) + enforced in [mcp_broker.py](/home/samarth/Bastian_MVP/backend/bastion/mcp_broker.py)
- Tool responses are wrapped with `zone` and `classification` metadata.

7. LLM Judge continuous/random inspection
- Implemented in [judge.py](/home/samarth/Bastian_MVP/backend/bastion/judge.py) (`should_sample`, `requires_forced_inspection`)
- Wired in [main.py](/home/samarth/Bastian_MVP/backend/main.py) and [mcp_broker.py](/home/samarth/Bastian_MVP/backend/bastion/mcp_broker.py)
- High-risk requests are always inspected; lower-risk traffic uses deterministic random sampling.

8. Client-side sanitization pipeline
- Implemented in [sanitizer.ts](/home/samarth/Bastian_MVP/frontend/lib/sanitizer.ts)
- Integrated in [page.tsx](/home/samarth/Bastian_MVP/frontend/app/page.tsx) with toggle + sanitized preview + metadata sent to backend.

9. Sandboxed/containerized tools
- Implemented as isolated modules in `backend/tools/`; container-level separation represented in Docker architecture and can be split into per-tool containers in production.

10. Azure-native security posture
- Azure OpenAI integration path in [main.py](/home/samarth/Bastian_MVP/backend/main.py)
- Azure Key Vault/Monitor/RBAC represented via config, comments, structured logging, and policy maps.

## Notes on Research Claim

The PDF references activation steering paper `arXiv:2601.10387`. This MVP uses a practical hosted-API approximation (embedding similarity) because raw internal activations are not available in standard cloud inference APIs.
