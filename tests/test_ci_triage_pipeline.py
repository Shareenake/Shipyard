
from unittest.mock import patch

from shipyard.agents.ci_triage.pipeline import (
    collect_failed_job_logs,
)


@patch("shipyard.agents.ci_triage.pipeline.get_job_logs")
@patch("shipyard.agents.ci_triage.pipeline.list_workflow_jobs")
@patch("shipyard.agents.ci_triage.pipeline.create_installation_token")
@patch("shipyard.agents.ci_triage.pipeline.generate_app_jwt")
def test_collect_failed_job_logs(
    mock_jwt,
    mock_token,
    mock_jobs,
    mock_logs,
):
    mock_jwt.return_value = "fake-jwt"

    mock_token.return_value = {
        "token": "fake-installation-token"
    }

    mock_jobs.return_value = [
        {
            "id": 1002,
            "name": "Test",
            "status": "completed",
            "conclusion": "failure",
            "steps": [
                {
                    "name": "Checkout",
                    "number": 1,
                    "status": "completed",
                    "conclusion": "success",
                },
                {
                    "name": "Run tests",
                    "number": 2,
                    "status": "completed",
                    "conclusion": "failure",
                },
            ],
        }
    ]

    mock_logs.return_value = (
        "Starting workflow\n"
        "Running tests\n"
        "ERROR: Test failed\n"
        "AssertionError: Expected 120\n"
        "Workflow failed"
    )

    results = collect_failed_job_logs(
        installation_id=12345,
        owner="Shareenake",
        repo="shipyard-devops-bot",
        run_id=123456,
        context_lines=2,
    )

    assert len(results) == 1

    result = results[0]

    assert result.context.job.name == "Test"
    assert result.context.failed_step.name == "Run tests"

    assert "ERROR: Test failed" in result.reduced_log.text
    assert result.reduced_log.original_line_count == 5

    mock_logs.assert_called_once_with(
        "fake-installation-token",
        "Shareenake",
        "shipyard-devops-bot",
        1002,
    )
