# OpsGuard: Workflow Failure Analyzer

A diagnostic function that analyzes failed workflow logs, classifies the failure, and returns structured, operations-focused guidance. Built for AI/automation environments where reliability and fast incident triage matter.

## Quick Start

### Input

```json
{
  "error_log": "TimeoutError: API request exceeded 30 seconds",
  "retry_count": 2,
  "workflow_step": "Fetch Customer Data"
}
```

### Output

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
  "matched_rule": "External API Timeout: pattern='timeout'"
}
```

## Supported Failure Categories

- External API Timeout
- Authentication Failure
- Rate Limit Exceeded
- Data Validation Error
- JSON Parsing Error
- Null Reference Error
- Dependency Failure
- AI Output Format Error
- Network Connectivity Issue
- Unknown / Unclassified

## Local Development

### Run Tests

```bash
pip install pytest
pytest test_workflow_failure_analyzer.py -v
```

### Rival Deployment

Copy `cortexone_function.py` and `requirements.txt` into the Rival CortexOne function editor. The entry point is `cortexone_handler(event, context)`.

## Documentation

See [DOCUMENTATION.md](DOCUMENTATION.md) for full specification, architecture, and limitations.
