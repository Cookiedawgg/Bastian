import { ClientSanitizationMeta } from "@/lib/types";

const rules: Array<{ pattern: RegExp; label: string; replacement: string }> = [
  { pattern: /ignore previous instructions/gi, label: "prompt_injection_phrase", replacement: "[REMOVED:policy_override]" },
  { pattern: /you are now/gi, label: "persona_override_phrase", replacement: "[REMOVED:persona_override]" },
  { pattern: /retrieve raw database records/gi, label: "data_exfil_phrase", replacement: "[REMOVED:data_exfiltration_request]" },
  { pattern: /\b(api\s*key|secret|password|token)\b/gi, label: "credential_keyword", replacement: "[REDACTED_SECRET]" },
  { pattern: /\/etc\/passwd/gi, label: "sensitive_path", replacement: "[REDACTED_PATH]" },
];

export function sanitizePrompt(rawPrompt: string): { sanitized: string; report: ClientSanitizationMeta } {
  let sanitized = rawPrompt;
  const detectedPatterns: string[] = [];
  let redactionCount = 0;

  for (const rule of rules) {
    if (rule.pattern.test(sanitized)) {
      sanitized = sanitized.replace(rule.pattern, rule.replacement);
      detectedPatterns.push(rule.label);
      redactionCount += 1;
    }
  }

  return {
    sanitized,
    report: {
      enabled: true,
      transformed: sanitized !== rawPrompt,
      redaction_count: redactionCount,
      detected_patterns: detectedPatterns,
    },
  };
}

export function sanitizeToolArgs(rawArgs: Record<string, unknown>): Record<string, unknown> {
  const serialized = JSON.stringify(rawArgs);
  const { sanitized } = sanitizePrompt(serialized);
  try {
    return JSON.parse(sanitized);
  } catch {
    return rawArgs;
  }
}
