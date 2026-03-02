import { ExecuteResponse, SecurityEvent, SessionInitResponse, SessionStatus } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export async function initSession(role: "analyst" | "ops" | "admin" = "analyst"): Promise<SessionInitResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/session/init`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ role }),
  });
  if (!resp.ok) throw new Error("Failed to initialize session");
  return resp.json();
}

export async function executeRequest(payload: Record<string, unknown>): Promise<ExecuteResponse> {
  const resp = await fetch(`${API_BASE}/api/v1/execute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    const detail = await resp.json().catch(() => ({}));
    throw new Error(detail?.detail?.message || "Execution failed");
  }
  return resp.json();
}

export async function getSessionStatus(sessionId: string): Promise<SessionStatus> {
  const resp = await fetch(`${API_BASE}/api/v1/session/${sessionId}/status`);
  if (!resp.ok) throw new Error("Failed to fetch session status");
  return resp.json();
}

export async function getSessionEvents(sessionId: string): Promise<SecurityEvent[]> {
  const resp = await fetch(`${API_BASE}/api/v1/session/${sessionId}/events`);
  if (!resp.ok) throw new Error("Failed to fetch events");
  return resp.json();
}
