"""
OpsGuard: Workflow Failure Analyzer

A diagnostic function that analyzes failed workflow logs, classifies the failure,
and returns structured, operations-focused guidance.
"""

import json
from enum import Enum
from typing import Any, Dict, List, Tuple, Optional


class FailureCategory(str, Enum):
    EXTERNAL_API_TIMEOUT = "External API Timeout"
    AUTHENTICATION_FAILURE = "Authentication Failure"
    RATE_LIMIT_EXCEEDED = "Rate Limit Exceeded"
    DATA_VALIDATION_ERROR = "Data Validation Error"
    JSON_PARSING_ERROR = "JSON Parsing Error"
    NULL_REFERENCE_ERROR = "Null Reference Error"
    DEPENDENCY_FAILURE = "Dependency Failure"
    AI_OUTPUT_FORMAT_ERROR = "AI Output Format Error"
    NETWORK_CONNECTIVITY_ISSUE = "Network Connectivity Issue"
    UNKNOWN = "Unknown / Unclassified"


class Severity(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


# Configurable keyword rules for classification (easy to extend)
CATEGORY_KEYWORDS: Dict[FailureCategory, List[str]] = {
    FailureCategory.EXTERNAL_API_TIMEOUT: ["timeout", "timed out", "request exceeded"],
    FailureCategory.AUTHENTICATION_FAILURE: ["401", "unauthorized", "invalid token"],
    FailureCategory.RATE_LIMIT_EXCEEDED: ["429", "too many requests", "rate limit"],
    FailureCategory.JSON_PARSING_ERROR: ["jsondecodeerror", "expecting value", "malformed json"],
    FailureCategory.NULL_REFERENCE_ERROR: ["nonetype", "null reference"],
    FailureCategory.NETWORK_CONNECTIVITY_ISSUE: ["connectionerror", "connection refused", "dns"],
    FailureCategory.AI_OUTPUT_FORMAT_ERROR: ["keyerror: 'choices'", "keyerror: \"choices\""],
    FailureCategory.DATA_VALIDATION_ERROR: ["validation", "schema mismatch", "failed validation"],
    FailureCategory.DEPENDENCY_FAILURE: ["modulenotfounderror", "module not found", "dependency"],
}


def classify_failure(
    error_log: str,
    status_code: Optional[int] = None,
) -> Tuple[FailureCategory, str]:
    """
    Classify the failure using HTTP status_code (if present) and keyword rules.

    Returns (category, matched_rule_description).
    """
    log = error_log.lower()

    # 1) Status-code based hints if provided
    if status_code == 401:
        return FailureCategory.AUTHENTICATION_FAILURE, "status_code==401"
    if status_code == 403:
        return FailureCategory.AUTHENTICATION_FAILURE, "status_code==403"
    if status_code == 429:
        return FailureCategory.RATE_LIMIT_EXCEEDED, "status_code==429"
    if status_code is not None and 500 <= status_code < 600 and "timeout" in log:
        return FailureCategory.EXTERNAL_API_TIMEOUT, f"status_code=={status_code} & 'timeout'"

    # 2) Keyword-based rules
    for category, patterns in CATEGORY_KEYWORDS.items():
        for pattern in patterns:
            if pattern in log:
                return category, f"{category.value}: pattern='{pattern}'"

    # 3) Default fallback: no rule matched
    return FailureCategory.UNKNOWN, "No status_code/keyword rule matched"


def map_severity_and_ops(category: FailureCategory) -> Dict[str, Any]:
    """Map a failure category to severity and operational guidance."""
    if category in {FailureCategory.AUTHENTICATION_FAILURE, FailureCategory.NULL_REFERENCE_ERROR}:
        return {
            "severity": Severity.HIGH.value,
            "is_retryable": False,
            "escalation_required": True,
            "suggested_retry_delay_seconds": 0,
        }

    if category in {
        FailureCategory.EXTERNAL_API_TIMEOUT,
        FailureCategory.RATE_LIMIT_EXCEEDED,
        FailureCategory.NETWORK_CONNECTIVITY_ISSUE,
    }:
        return {
            "severity": Severity.MEDIUM.value,
            "is_retryable": True,
            "escalation_required": False,
            "suggested_retry_delay_seconds": 10 if category == FailureCategory.EXTERNAL_API_TIMEOUT else 30,
        }

    if category in {
        FailureCategory.JSON_PARSING_ERROR,
        FailureCategory.DATA_VALIDATION_ERROR,
        FailureCategory.AI_OUTPUT_FORMAT_ERROR,
    }:
        return {
            "severity": Severity.LOW.value,
            "is_retryable": False,
            "escalation_required": False,
            "suggested_retry_delay_seconds": 0,
        }

    # UNKNOWN
    return {
        "severity": Severity.MEDIUM.value,
        "is_retryable": False,
        "escalation_required": False,
        "suggested_retry_delay_seconds": 0,
    }


def adjust_severity_for_retries(base_severity: str, retry_count: int) -> str:
    """
    Escalate severity when the same error has already been retried multiple times.
    """
    if base_severity == Severity.MEDIUM.value and retry_count >= 3:
        return Severity.HIGH.value
    return base_severity


def build_explanation(category: FailureCategory) -> Dict[str, str]:
    """Return RCA, remediation, and prevention text for each category."""
    if category == FailureCategory.EXTERNAL_API_TIMEOUT:
        return {
            "root_cause_analysis": "The external API did not respond within the configured timeout window.",
            "recommended_action": "Increase the timeout or add exponential backoff retries for transient failures.",
            "preventative_measure": "Monitor API latency and consider a circuit breaker to protect the workflow.",
        }

    if category == FailureCategory.AUTHENTICATION_FAILURE:
        return {
            "root_cause_analysis": "The request failed authentication (for example, invalid or expired credentials).",
            "recommended_action": "Verify API keys, tokens, and associated permissions.",
            "preventative_measure": "Automate credential rotation and add alerts for repeated auth failures.",
        }

    if category == FailureCategory.RATE_LIMIT_EXCEEDED:
        return {
            "root_cause_analysis": "The upstream service rate limit was exceeded.",
            "recommended_action": "Implement backoff, jitter, and respect rate-limit headers.",
            "preventative_measure": "Monitor call volume and add throttling to avoid hitting provider limits.",
        }

    if category == FailureCategory.JSON_PARSING_ERROR:
        return {
            "root_cause_analysis": "The system could not parse JSON from the response or payload.",
            "recommended_action": "Validate and sanitize JSON before processing.",
            "preventative_measure": "Add schema validation and logging of malformed payloads.",
        }

    if category == FailureCategory.NULL_REFERENCE_ERROR:
        return {
            "root_cause_analysis": "A required value was null/None at runtime.",
            "recommended_action": "Add guards or defaults for optional fields before access.",
            "preventative_measure": "Strengthen input validation and null checks on critical paths.",
        }

    if category == FailureCategory.DEPENDENCY_FAILURE:
        return {
            "root_cause_analysis": "A required dependency or module was unavailable at runtime.",
            "recommended_action": "Ensure all dependencies are installed and correctly versioned.",
            "preventative_measure": "Add startup checks and health probes for critical dependencies.",
        }

    if category == FailureCategory.AI_OUTPUT_FORMAT_ERROR:
        return {
            "root_cause_analysis": "The AI model returned output in an unexpected format.",
            "recommended_action": "Add robust parsing and fallbacks when model output is incomplete.",
            "preventative_measure": "Constrain model outputs with stricter prompts and schema validation.",
        }

    if category == FailureCategory.NETWORK_CONNECTIVITY_ISSUE:
        return {
            "root_cause_analysis": "The request failed due to network connectivity problems.",
            "recommended_action": "Retry with backoff and verify network and DNS configuration.",
            "preventative_measure": "Introduce network health checks and alternate endpoints where possible.",
        }

    if category == FailureCategory.DATA_VALIDATION_ERROR:
        return {
            "root_cause_analysis": "Incoming data did not meet the expected schema or constraints.",
            "recommended_action": "Validate data early and return clear error messages to upstream callers.",
            "preventative_measure": "Establish strict contracts and automated schema checks for inputs.",
        }

    # UNKNOWN: error_log was empty OR text did not match any rule
    return {
        "root_cause_analysis": (
            "The failure did not match any of the predefined patterns, or the error_log "
            "was too generic to classify reliably."
        ),
        "recommended_action": (
            "Review the raw error_log and extend the analyzer rules if this represents a "
            "recurring failure pattern."
        ),
        "preventative_measure": (
            "Continuously enrich failure patterns as new issues are discovered, and ensure "
            "that workflows capture detailed, structured error logs."
        ),
    }


def analyze_failure(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Core analyzer: takes an event dict and returns structured diagnostics.
    """
    error_log = (event.get("error_log") or "").strip()
    workflow_step = event.get("workflow_step")
    retry_count = int(event.get("retry_count", 0) or 0)
    status_code = event.get("status_code")

    if not error_log:
        return {
            "failure_category": FailureCategory.UNKNOWN.value,
            "severity": Severity.MEDIUM.value,
            "root_cause_analysis": (
                "No error_log was provided to the analyzer, so the failure could not be "
                "classified into a specific category."
            ),
            "recommended_action": "Pass the raw error message or stack trace in the error_log field.",
            "preventative_measure": "Ensure all failing workflow steps capture and forward their error logs.",
            "is_retryable": False,
            "escalation_required": False,
            "suggested_retry_delay_seconds": 0,
            "confidence": 0.0,
            "workflow_step": workflow_step,
            "retry_count": retry_count,
            "raw_error_log": error_log,
            "matched_rule": "No error_log present",
            "status_code": status_code,
        }

    category, matched_rule = classify_failure(error_log, status_code=status_code)
    ops = map_severity_and_ops(category)
    explanation = build_explanation(category)
    final_severity = adjust_severity_for_retries(ops["severity"], retry_count)
    confidence = 0.9 if category is not FailureCategory.UNKNOWN else 0.5

    return {
        "failure_category": category.value,
        "severity": final_severity,
        "root_cause_analysis": explanation["root_cause_analysis"],
        "recommended_action": explanation["recommended_action"],
        "preventative_measure": explanation["preventative_measure"],
        "is_retryable": ops["is_retryable"],
        "escalation_required": ops["escalation_required"],
        "suggested_retry_delay_seconds": ops["suggested_retry_delay_seconds"],
        "confidence": confidence,
        "workflow_step": workflow_step,
        "retry_count": retry_count,
        "raw_error_log": error_log,
        "matched_rule": matched_rule,
        "status_code": status_code,
    }


def cortexone_handler(event, context):
    """
    Entry point for Rival CortexOne.
    Expects `event` to be a dict with error_log and optional metadata.
    """
    analysis = analyze_failure(event or {})
    print(analysis)
    return {
        "statusCode": 200,
        "body": json.dumps(analysis)
    }
