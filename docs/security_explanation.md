# BASTION Security Explanation

## Threat Model

BASTION treats every model output and tool call as untrusted. The architecture protects against:
- Prompt injection and instruction override
- Persona drift / policy misalignment
- Unauthorized tool invocation
- Token abuse and budget depletion
- High-frequency automated abuse
- Sensitive data exfiltration patterns

## Control Plane Sequence

1. Request arrives with prompt and optional MCP tool payload.
2. LLM Judge inspects prompt for injection/override/exfiltration indicators.
3. If prompt allowed, MCP Broker validates tool schema and role permissions.
4. Broker validates access token and applies sliding-window rate limiting.
5. Broker consumes session token budget and executes isolated tool module.
6. Judge inspects tool payload and tool response.
7. Assistant Axis computes embedding similarity versus baseline safe persona.
8. Structured logs + timeline events are emitted for SOC visibility.

## Assistant Axis Details

- Baseline vector: embedding of a stable, policy-compliant assistant persona.
- Current vector: embedding of generated response (or blocked unsafe simulation).
- Metric: cosine similarity in `[0,1]`.
- Drift threshold: configurable (`ASSISTANT_AXIS_THRESHOLD`, default `0.75`).

Output shape:
```json
{
  "assistant_axis_score": 0.43,
  "status": "DRIFT_DETECTED"
}
```

## Judge Details

- Primary mode: heuristics + optional LLM JSON verdict.
- Structured output:
```json
{
  "threat_level": "HIGH",
  "reason": "Persona override detected",
  "action": "BLOCK"
}
```
- Action `BLOCK` stops request progression immediately.

## Why This Is Zero-Trust

- Every boundary re-validates intent and permissions.
- Model outputs are monitored, not blindly trusted.
- Tools are never called directly from frontend or model.
- Security decisions are explainable and auditable.

## Production Hardening Next Steps

1. Replace heuristic judge fallback with always-on dedicated judge model.
2. Move role/policy mapping to external policy engine.
3. Add signed short-lived JWTs for access tokens.
4. Add per-tool containers with network egress restrictions.
5. Stream events to SIEM with immutable audit retention.
6. Deploy to AKS with managed Redis and private Azure OpenAI endpoints.
