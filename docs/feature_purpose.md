# Feature Purpose Guide (What each feature does)

1. Attack Simulator Panel
- Purpose: lets judges trigger known attack and safe scenarios quickly.
- Value: proves controls activate under realistic adversarial inputs.

2. Client-Side Sanitization Toggle + Preview
- Purpose: sanitizes dangerous phrases before sending requests.
- Value: demonstrates pre-ingress defense and safe input handling strategy.

3. LLM Judge Verdict Badges
- Purpose: explain why traffic is allowed/warned/blocked.
- Value: human-auditable decision trace, not opaque blocking.

4. Assistant Axis Dashboard
- Purpose: monitors behavior consistency with safe assistant persona.
- Value: catches alignment/persona drift beyond explicit signature rules.

5. Axis Historical Chart
- Purpose: visualize trend across sequential requests.
- Value: helps spot gradual manipulation attempts over time.

6. MCP Call Inspector JSON
- Purpose: inspect payloads, verdicts, zone, sanitization metadata, and tool outputs.
- Value: direct transparency into brokered execution pipeline.

7. Token Balance Counter
- Purpose: display remaining MCP capability budget.
- Value: demonstrates bounded-risk sessions and anti-abuse quotas.

8. Rate Limit Remaining Counter
- Purpose: display current per-minute capacity.
- Value: demonstrates anti-automation throttle for model extraction attempts.

9. Security Event Timeline
- Purpose: chronological incident log with severity colors.
- Value: SOC-style observability for post-incident review and live demo clarity.

10. Data Zone Labeling
- Purpose: identifies compartment where tool data belongs.
- Value: demonstrates data segmentation and least-privilege zone access.

11. Unauthorized Tool Blocking
- Purpose: prevent role from invoking disallowed tools.
- Value: enforces RBAC and minimizes blast radius.

12. Token Exhaustion Blocking
- Purpose: hard-stop sessions that consume their budget.
- Value: caps cost and risk from compromised/looping agents.

13. Rate Limit Blocking
- Purpose: stops rapid bursts of tool calls.
- Value: reduces automated abuse and extraction attacks.

14. Structured Logging
- Purpose: machine-parseable event logs.
- Value: integrates with enterprise monitoring and compliance workflows.
