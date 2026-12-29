
from shipyard.agents.ci_triage.classifier import (
    identify_failed_jobs,
)


def test_identify_failed_job_and_first_failed_step():

    jobs = [
        {
            "id": 1001,
            "name": "Build",
            "status": "completed",
            "conclusion": "success",
            "steps": [
                {
                    "name": "Checkout",
                    "number": 1,
                    "conclusion": "success",
                }
            ],
        },
        {
            "id": 1002,
            "name": "Test",
            "status": "completed",
            "conclusion": "failure",
            "steps": [
                {
                    "name": "Checkout",
                    "number": 1,
                    "conclusion": "success",
                },
                {
                    "name": "Run tests",
                    "number": 2,
                    "conclusion": "failure",
                },
                {
                    "name": "Upload artifacts",
                    "number": 3,
                    "conclusion": "skipped",
                },
            ],
        },
    ]

    results = identify_failed_jobs(jobs)

    assert len(results) == 1

    assert results[0].job.name == "Test"

    assert results[0].failed_step.name == "Run tests"

    assert results[0].failed_step.number == 2
