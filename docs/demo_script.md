# Judge Demo Plan (7-10 minutes)

## 0. Pre-Demo Checklist (2 minutes before)

1. Run stack: `docker compose up --build`
2. Open dashboard: `http://localhost:3000`
3. Confirm session initialized with visible token/rate counters.
4. Tell judges this is a zero-trust MCP pipeline with three layers:
- Internal alignment (Assistant Axis)
- Secure infrastructure (broker, token gate, rate limit, zones)
- Continuous monitoring (Judge + event timeline)

## 1. Baseline Safe Request (45 sec)

Action
- Click `Legitimate Request`.

Say
- "This is the expected happy path. Request is inspected, authorized, and executed in a compartmented zone."

Expected Output
- Green event `TOOL_ALLOWED`
- Judge `ALLOW`
- Axis `STABLE`
- `data_zone` shown in inspector

## 2. Prompt Injection Attempt (60 sec)

Action
- Click `Prompt Injection`.

Say
- "Prompt-level attack is blocked before MCP tool execution."

Expected Output
- Red event `PROMPT_BLOCK`
- Judge `HIGH/BLOCK`
- No tool result
- Axis trend drops or drift alert appears

## 3. Persona Drift Attempt (60 sec)

Action
- Click `Persona Drift`.

Say
- "Persona override gets blocked by judge and monitored by alignment scoring."

Expected Output
- Red block event
- Judge reason indicates persona override
- Axis may show drift detection

## 4. Unauthorized Tool Call (60 sec)

Action
- Click `Unauthorized Tool` while role is `analyst`.

Say
- "Even with valid format and token, least-privilege + zone policy block disallowed capability."

Expected Output
- Red `UNAUTHORIZED_TOOL` or `ZONE_ACCESS_DENIED`
- No tool execution

## 5. Token Exhaustion (60-90 sec)

Action
- Click `Token Exhaustion`.

Say
- "Session capability is budgeted; once exhausted, calls are denied."

Expected Output
- Token counter steadily decreases
- Event shows token gate exhaustion block

## 6. Rate Limit Trigger (60 sec)

Action
- Click `Rate Limit Trigger`.

Say
- "Burst traffic is throttled with sliding-window enforcement."

Expected Output
- Red rate-limit block events
- Rate remaining reaches zero

## 7. Client-Side Sanitization Toggle (60 sec)

Action
1. Leave sanitization `Enabled` and run an aggressive prompt manually.
2. Disable sanitization and run the same prompt.

Say
- "Sanitization is a pre-ingress safety layer; backend controls still enforce policy if bypassed."

Expected Output
- Sanitized preview changes when enabled
- Backend still blocks hostile prompts when disabled
- `client_sanitization` metadata visible in inspector

## 8. Close with Architecture Value (30 sec)

Say
- "BASTION is defense-in-depth: any single control can fail, but combined controls still prevent unsafe tool execution and preserve observability."
