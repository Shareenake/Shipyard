"""Compatibility wrappers for read-only GitHub REST API calls.

Prefer using `GitHubReadClient` directly for new code. Write operations live
exclusively in `shipyard.github.write_client.GitHubWriteClient`, imported only
by `shipyard.actions.executor`.
"""

from typing import Any

from shipyard.github.auth import (
    GITHUB_API_URL,
    create_installation_token,
    get_app_info,
    list_app_installations,
)
from shipyard.github.read_client import GitHubReadClient

__all__ = [
    "GITHUB_API_URL",
    "GitHubReadClient",
    "create_installation_token",
    "find_prs_by_commit_sha",
    "get_app_info",
    "get_job_logs",
    "get_pull_request",
    "get_pull_request_diff",
    "get_repository",
    "list_app_installations",
    "list_pull_request_files",
    "list_pull_requests",
    "list_workflow_jobs",
    "list_workflow_runs",
]


def get_repository(access_token: str, owner: str, repo: str) -> dict[str, Any]:
    """Retrieve repository information from GitHub."""
    return GitHubReadClient(access_token=access_token).get_repository(owner, repo)


def get_pull_request(
    access_token: str,
    owner: str,
    repo: str,
    pull_number: int,
) -> dict[str, Any]:
    """Retrieve a single pull request from GitHub."""
    return GitHubReadClient(access_token=access_token).get_pull_request(
        owner, repo, pull_number
    )


def list_pull_requests(
    access_token: str,
    owner: str,
    repo: str,
    state: str = "open",
) -> list[dict[str, Any]]:
    """Retrieve pull requests from a GitHub repository."""
    return GitHubReadClient(access_token=access_token).list_pull_requests(
        owner, repo, state=state
    )


def list_pull_request_files(
    access_token: str,
    owner: str,
    repo: str,
    pull_number: int,
) -> list[dict[str, Any]]:
    """Retrieve files changed in a pull request."""
    return GitHubReadClient(access_token=access_token).list_pull_request_files(
        owner, repo, pull_number
    )


def get_pull_request_diff(
    access_token: str,
    owner: str,
    repo: str,
    pull_number: int,
) -> str:
    """Retrieve the unified diff for a pull request."""
    return GitHubReadClient(access_token=access_token).get_pull_request_diff(
        owner, repo, pull_number
    )


def find_prs_by_commit_sha(
    access_token: str,
    owner: str,
    repo: str,
    sha: str,
) -> list[dict[str, Any]]:
    """Find pull requests associated with a commit SHA."""
    return GitHubReadClient(access_token=access_token).find_prs_by_commit_sha(
        owner, repo, sha
    )


def list_workflow_runs(
    access_token: str,
    owner: str,
    repo: str,
    branch: str | None = None,
    status: str | None = None,
    per_page: int = 20,
) -> list[dict[str, Any]]:
    """Retrieve GitHub Actions workflow runs for a repository."""
    return GitHubReadClient(access_token=access_token).list_workflow_runs(
        owner,
        repo,
        branch=branch,
        status=status,
        per_page=per_page,
    )


def list_workflow_jobs(
    access_token: str,
    owner: str,
    repo: str,
    run_id: int,
) -> list[dict[str, Any]]:
    """Retrieve all jobs for a workflow run."""
    return GitHubReadClient(access_token=access_token).list_workflow_jobs(
        owner, repo, run_id
    )


def get_job_logs(
    access_token: str,
    owner: str,
    repo: str,
    job_id: int,
) -> str:
    """Download logs for a specific GitHub Actions job."""
    return GitHubReadClient(access_token=access_token).get_job_logs(
        owner, repo, job_id
    )
