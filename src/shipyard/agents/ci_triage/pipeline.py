
from dataclasses import dataclass

from shipyard.github.auth import generate_app_jwt
from shipyard.github.client import (
    create_installation_token,
    list_workflow_jobs,
    get_job_logs,
)

from shipyard.agents.ci_triage.classifier import (
    identify_failed_jobs,
)
from shipyard.agents.ci_triage.log_reducer import (
    ReducedLog,
    reduce_log,
)
from shipyard.agents.ci_triage.models import (
    FailedJobContext,
)


@dataclass
class FailedJobLog:
    context: FailedJobContext
    reduced_log: ReducedLog


def collect_failed_job_logs(
    installation_id: int,
    owner: str,
    repo: str,
    run_id: int,
    max_lines: int = 100,
    context_lines: int = 3,
) -> list[FailedJobLog]:
    """
    Retrieve failed GitHub Actions jobs and reduce their logs.

    This function performs deterministic data collection.
    It does not call an LLM or modify GitHub.
    """

    # 1. Generate GitHub App JWT.
    jwt_token = generate_app_jwt()

    # 2. Exchange JWT for installation access token.
    token_data = create_installation_token(
        jwt_token,
        installation_id,
    )

    access_token = token_data.get("token")

    if not access_token:
        raise RuntimeError(
            "GitHub installation token was not returned."
        )

    # 3. Retrieve all jobs belonging to this workflow run.
    jobs = list_workflow_jobs(
        access_token,
        owner,
        repo,
        run_id,
    )

    # 4. Identify failed jobs and their first failed steps.
    failed_jobs = identify_failed_jobs(jobs)

    results: list[FailedJobLog] = []

    # 5. Download and reduce each failed job's log.
    for failed_context in failed_jobs:

        raw_log = get_job_logs(
            access_token,
            owner,
            repo,
            failed_context.job.id,
        )

        reduced_log = reduce_log(
            raw_log,
            max_lines=max_lines,
            context_lines=context_lines,
        )

        # Attach reduced text to the context for future LLM use.
        failed_context.log_text = reduced_log.text

        results.append(
            FailedJobLog(
                context=failed_context,
                reduced_log=reduced_log,
            )
        )

    return results
