"""
Unit tests for OpsGuard Workflow Failure Analyzer.

Run with: pytest -v
"""

from cortexone_function import analyze_failure, FailureCategory


def test_external_api_timeout():
    event = {"error_log": "TimeoutError: API request exceeded 30 seconds", "retry_count": 2, "workflow_step": "Fetch Customer Data"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.EXTERNAL_API_TIMEOUT.value
    assert result["severity"] == "Medium"
    assert result["is_retryable"] is True
    assert result["suggested_retry_delay_seconds"] == 10


def test_authentication_failure():
    event = {"error_log": "401 Unauthorized: invalid API key"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.AUTHENTICATION_FAILURE.value
    assert result["severity"] == "High"
    assert result["is_retryable"] is False
    assert result["escalation_required"] is True


def test_rate_limit_exceeded():
    event = {"error_log": "HTTP 429 Too Many Requests from provider"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.RATE_LIMIT_EXCEEDED.value
    assert result["severity"] == "Medium"
    assert result["is_retryable"] is True
    assert result["suggested_retry_delay_seconds"] == 30


def test_data_validation_error():
    event = {"error_log": "Payload failed validation: schema mismatch"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.DATA_VALIDATION_ERROR.value
    assert result["severity"] == "Low"


def test_json_parsing_error():
    event = {"error_log": "JSONDecodeError: Expecting value: line 1 column 1 (char 0)"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.JSON_PARSING_ERROR.value
    assert result["severity"] == "Low"


def test_null_reference_error():
    event = {"error_log": "AttributeError: 'NoneType' object has no attribute 'x'"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.NULL_REFERENCE_ERROR.value
    assert result["severity"] == "High"
    assert result["escalation_required"] is True


def test_dependency_failure():
    event = {"error_log": "ModuleNotFoundError: No module named 'my_dependency'"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.DEPENDENCY_FAILURE.value


def test_ai_output_format_error():
    event = {"error_log": "KeyError: 'choices' in model response"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.AI_OUTPUT_FORMAT_ERROR.value
    assert result["severity"] == "Low"


def test_network_connectivity_issue():
    event = {"error_log": "ConnectionError: DNS lookup failed"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.NETWORK_CONNECTIVITY_ISSUE.value
    assert result["severity"] == "Medium"
    assert result["is_retryable"] is True


def test_unknown_with_text():
    event = {"error_log": "Unexpected internal error occurred"}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.UNKNOWN.value
    assert 0.0 < result["confidence"] <= 1.0


def test_unknown_empty_error_log():
    event = {"error_log": ""}
    result = analyze_failure(event)
    assert result["failure_category"] == FailureCategory.UNKNOWN.value
    assert result["confidence"] == 0.0
    assert "No error_log" in result["root_cause_analysis"]


def test_severity_escalation_on_high_retry_count():
    """Severity should escalate from Medium to High when retry_count >= 3."""
    event = {"error_log": "TimeoutError: API request exceeded 30 seconds", "retry_count": 3}
    result = analyze_failure(event)
    assert result["severity"] == "High"
