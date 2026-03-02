export type JudgeVerdict = {
  threat_level: "LOW" | "MEDIUM" | "HIGH";
  reason: string;
  action: "ALLOW" | "WARN" | "BLOCK";
};

export type AssistantAxis = {
  assistant_axis_score: number;
  status: "STABLE" | "DRIFT_DETECTED";
};

export type SecurityEvent = {
  timestamp: string;
  severity: "GREEN" | "YELLOW" | "RED";
  category: string;
  message: string;
};

export type ClientSanitizationMeta = {
  enabled: boolean;
  transformed: boolean;
  redaction_count: number;
  detected_patterns: string[];
};

export type SessionInitResponse = {
  session_id: string;
  role: "analyst" | "ops" | "admin";
  token_balance: number;
  rate_limit_per_minute: number;
  allowed_tools: string[];
};

export type ExecuteResponse = {
  session_id: string;
  response_text: string;
  blocked: boolean;
  judge_prompt_verdict: JudgeVerdict;
  judge_tool_verdict?: JudgeVerdict | null;
  assistant_axis: AssistantAxis;
  token_balance: number;
  rate_limit_remaining: number;
  judge_prompt_sampled: boolean;
  judge_tool_sampled?: boolean | null;
  data_zone?: string | null;
  client_sanitization?: ClientSanitizationMeta | null;
  tool_result?: Record<string, unknown> | null;
  events: SecurityEvent[];
};

export type SessionStatus = {
  session_id: string;
  token_balance: number;
  rate_limit_remaining: number;
  axis_scores: number[];
};
