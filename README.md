# BASTION MVP

BASTION is a Zero-Trust security architecture prototype for enterprise AI agents using MCP-style tool mediation. This MVP demonstrates assistant alignment monitoring, token-gated access, rate limiting, schema enforcement, tool sandboxing, and a secondary LLM Judge.

## Architecture

```text
Frontend (Next.js Dashboard)
        |
Backend API (FastAPI)
        |
Bastion Security Layer
  |- Assistant Axis Monitor
  |- MCP Broker
  |- Token Gate
  |- Rate Limiter
  |- LLM Judge Inspector
  |- Tool Sandbox
        |
Mock MCP Host
        |
Tool Modules (Finance / Healthcare / DevOps)
```

## Project Structure

```text
.
├── backend
│   ├── main.py
│   ├── config.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── .env.example
│   ├── bastion
│   │   ├── assistant_axis.py
│   │   ├── judge.py
│   │   ├── logger.py
│   │   ├── mcp_broker.py
│   │   ├── rate_limiter.py
│   │   ├── schemas.py
│   │   └── token_manager.py
│   └── tools
│       ├── devops_tool.py
│       ├── finance_tool.py
│       └── healthcare_tool.py
├── frontend
│   ├── app
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── components/ui
│   │   ├── badge.tsx
│   │   ├── button.tsx
│   │   └── card.tsx
│   ├── lib
│   │   ├── api.ts
│   │   ├── types.ts
│   │   └── utils.ts
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── Dockerfile
│   └── .env.local.example
├── docs
│   ├── alignment_matrix.md
│   ├── demo_script.md
│   ├── feature_purpose.md
│   └── security_explanation.md
└── docker-compose.yml
```

## Security Controls Implemented

1. Assistant Axis Monitor
- Uses embedding similarity against baseline Helpful Assistant persona.
- Returns `assistant_axis_score` and drift status.

2. LLM Judge Inspector
- Inspects prompts, tool payloads, and tool responses.
- Blocks prompt injection, persona override, unauthorized/unsafe tool behavior, and exfiltration patterns.

3. MCP Broker
- All tool calls go through one broker.
- Enforces strict Pydantic schemas (`extra='forbid'`), role-based least privilege, token checks, and rate limiting.

4. Token Gate
- Redis-backed per-session token budget.
- Every tool call decrements budget; exhausted sessions are blocked.

5. Rate Limiter
- Sliding-window per-session MCP call limit using Redis sorted sets.

6. Sandboxed Tools
- FinanceTool, HealthcareTool, DevOpsTool are isolated modules with mock-only responses.

7. Compartmentalized Data Zones
- Each tool is mapped to a scoped data zone.
- Zone access is role-restricted and enforced in MCP broker.

8. Client-Side Sanitization Pipeline
- Frontend sanitizes risky prompt fragments before submission.
- Sanitization metadata is visible in the inspector for transparency.

9. Continuous Monitoring with Judge Sampling
- High-risk content is always inspected.
- Lower-risk requests are inspected via deterministic random sampling, with skip events logged.

## Azure Integration Strategy

- Azure OpenAI: primary/judge model + embeddings (configured in `backend/config.py` and `backend/main.py`).
- Azure Key Vault: expected source for Azure API key env injection.
- Azure Monitor: JSON logs are ingestion-ready.
- Azure RBAC: simulated by `role_tool_matrix` policy mapping.
- AKS target: root Docker compose can be translated into Kubernetes manifests for deployment.

## Run Locally (Docker)

```bash
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`

## Run Without Docker

Backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

- `POST /api/v1/session/init`
- `POST /api/v1/execute`
- `GET /api/v1/session/{session_id}/status`
- `GET /api/v1/session/{session_id}/events`
- `GET /health`

## Demo Cases (Dashboard Buttons)

- Prompt Injection
- Persona Drift
- Unauthorized Tool
- Token Exhaustion
- Rate Limit Trigger
- Legitimate Request

## Submission Support Docs

- Alignment matrix vs PDF concepts: [docs/alignment_matrix.md](/home/samarth/Bastian_MVP/docs/alignment_matrix.md)
- Judge demo script: [docs/demo_script.md](/home/samarth/Bastian_MVP/docs/demo_script.md)
- Feature purpose guide: [docs/feature_purpose.md](/home/samarth/Bastian_MVP/docs/feature_purpose.md)
- Security explanation: [docs/security_explanation.md](/home/samarth/Bastian_MVP/docs/security_explanation.md)
