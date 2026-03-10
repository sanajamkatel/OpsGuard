# OpsGuard: Workflow Failure Analyzer

## Overview

OpsGuard is a diagnostic function that analyzes failed workflow logs, classifies the failure into well-defined categories, and returns structured, operations-focused guidance. It is designed for AI/ML and automation environments where reliability and fast incident triage matter.

---

## What OpsGuard Does

- **Failure classification** — Detects and categorizes failures such as external API timeouts, authentication failures, rate limits, JSON parsing errors, data validation issues, null reference errors, dependency failures, AI output format errors, network connectivity issues, and Unknown / Unclassified.

- **Operational impact assessment** — Assigns a severity level and indicates whether the error is retryable and/or should be escalated.

- **Root-cause analysis** — Produces a concise explanation of the likely cause based on the detected pattern.

- **Remediation and prevention** — Suggests immediate fixes and preventative measures to reduce recurrence.

---

## Input and Output Specification

### Input Event

A JSON object representing a single failed workflow step.

- **Required**: `error_log` (string) — raw error message or stack trace.
- **Optional**: `workflow_step` (string), `retry_count` (int), `status_code` (int).

**Example input**

```json
{
  "error_log": "TimeoutError: API request exceeded 30 seconds",
  "retry_count": 2,
  "workflow_step": "Fetch Customer Data",
  "status_code": 504
}
```

### Output Analysis

- `failure_category`, `severity`, `root_cause_analysis`, `recommended_action`, `preventative_measure`
- `is_retryable`, `escalation_required`, `suggested_retry_delay_seconds`
- `confidence`, `workflow_step`, `retry_count`, `raw_error_log`, `matched_rule`, `status_code`

**Example output**

```json
{
  "failure_category": "External API Timeout",
  "severity": "Medium",
  "root_cause_analysis": "The external API did not respond within the configured timeout window.",
  "recommended_action": "Increase the timeout or add exponential backoff retries for transient failures.",
  "preventative_measure": "Monitor API latency and consider a circuit breaker to protect the workflow.",
  "is_retryable": true,
  "escalation_required": false,
  "suggested_retry_delay_seconds": 10,
  "confidence": 0.9,
  "workflow_step": "Fetch Customer Data",
  "retry_count": 2,
  "raw_error_log": "TimeoutError: API request exceeded 30 seconds",
  "matched_rule": "External API Timeout: pattern='timeout'",
  "status_code": 504
}
```

---

## Test Cases

| Test Case | Input `error_log` | Expected Category |
|-----------|-------------------|-------------------|
| TimeOut | `TimeoutError: API request exceeded 30 seconds` | External API Timeout |
| AuthFailure | `401 Unauthorized: invalid API key` | Authentication Failure |
| RateLimit | `HTTP 429 Too Many Requests from provider` | Rate Limit Exceeded |
| DataValidation | `Payload failed validation: schema mismatch` | Data Validation Error |
| JsonParsing | `JSONDecodeError: Expecting value: line 1 column 1 (char 0)` | JSON Parsing Error |
| NullReference | `AttributeError: 'NoneType' object has no attribute 'x'` | Null Reference Error |
| DependencyFailure | `ModuleNotFoundError: No module named 'my_dependency'` | Dependency Failure |
| AIOutputFormatError | `KeyError: 'choices' in model response` | AI Output Format Error |
| NetworkConnectivity | `ConnectionError: DNS lookup failed` | Network Connectivity Issue |
| UnknownText | `Unexpected internal error occurred` | Unknown / Unclassified |
| UnknownEmptyLog | `""` | Unknown / Unclassified |

---

## Strengths

- **Deterministic and explainable** — Classification is driven by explicit keyword and status-code rules, and the `matched_rule` field makes each decision auditable.

- **Ops-focused output** — Returns not just labels but severity, retry guidance, and escalation hints, making it directly useful for automation and incident response.

- **Context-aware** — Incorporates both `retry_count` and optional `status_code` to refine classification and escalate severity when the same issue repeats.

- **Lightweight and dependency-free** — Implemented in pure Python with no external libraries or network calls.

---

## Limitations and Future Directions

- **Rule-based, predefined categories** — Unfamiliar patterns fall back to `Unknown / Unclassified`. Future: externalize rules and add an AI-based fallback for unknown cases.

- **Single-event, stateless analysis** — Does not maintain history or detect trends. Future: forward outputs to a monitoring system to track spikes and recurring patterns.

- **Keyword and status-code driven** — May miss highly customized or non-English logs. Future: add an optional semantic/LLM layer for low-confidence cases.

- **Static severity and retry policy** — Future: make policies configurable per workflow or service to reflect different business priorities.
