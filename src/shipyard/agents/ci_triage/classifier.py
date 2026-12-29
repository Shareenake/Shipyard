
from shipyard.agents.ci_triage.models import (
    GitHubJob,
    FailedJobContext,
)


def identify_failed_jobs(
    jobs: list[dict],
) -> list[FailedJobContext]:
    """
    Identify failed GitHub Actions jobs and their
    first failed steps.

    This function does not call an LLM.
    """

    failed_contexts: list[FailedJobContext] = []

    for job_data in jobs:

        # Convert GitHub JSON into a validated model
        job = GitHubJob.model_validate(job_data)

        # Ignore jobs that did not fail
        if job.conclusion != "failure":
            continue

        # Find the first failed step
        failed_steps = [
            step
            for step in job.steps
            if step.conclusion == "failure"
        ]

        if not failed_steps:
            continue

        # Identify the earliest failed step
        first_failed_step = min(
            failed_steps,
            key=lambda step: step.number,
        )

        # Create investigation context
        context = FailedJobContext(
            job=job,
            failed_step=first_failed_step,
        )

        failed_contexts.append(context)

    return failed_contexts
