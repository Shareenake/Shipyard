"""Read-only GitHub REST API client."""

from typing import Any

import httpx

from shipyard.github.auth import GITHUB_API_URL, GitHubAppAuth


class GitHubReadClient:
    """Executes read-only (GET) calls against the GitHub REST API.

    Write operations intentionally live in `GitHubWriteClient` so that only
    the action executor can mutate repository state.
    """

    def __init__(
        self,
        access_token: str | None = None,
        *,
        installation_id: int | None = None,
        auth: GitHubAppAuth | None = None,
        api_url: str = GITHUB_API_URL,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._access_token = access_token
        self._installation_id = installation_id
        self._auth = auth or GitHubAppAuth(installation_id=installation_id)
        self._api_url = api_url.rstrip("/")
        self._http_client = http_client

    def _get_token(self) -> str:
        if self._access_token:
            return self._access_token
        return self._auth.get_installation_token(self._installation_id)

    def _headers(self, accept: str = "application/vnd.github+json") -> dict[str, str]:
        return {
            "Accept": accept,
            "Authorization": f"Bearer {self._get_token()}",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        accept: str = "application/vnd.github+json",
        timeout: float = 20.0,
        follow_redirects: bool = False,
    ) -> httpx.Response:
        url = f"{self._api_url}{path}"
        client = self._http_client or httpx
        return client.get(
            url,
            headers=self._headers(accept=accept),
            params=params,
            timeout=timeout,
            follow_redirects=follow_redirects,
        )

    def get_repository(self, owner: str, repo: str) -> dict[str, Any]:
        """Retrieve repository metadata."""
        response = self._get(f"/repos/{owner}/{repo}")
        if response.status_code != 200:
            raise RuntimeError(
                f"Repository lookup failed: {response.status_code} - {response.text}"
            )
        result: dict[str, Any] = response.json()
        return result

    def get_pull_request(self, owner: str, repo: str, pull_number: int) -> dict[str, Any]:
        """Retrieve a single pull request."""
        response = self._get(f"/repos/{owner}/{repo}/pulls/{pull_number}")
        if response.status_code != 200:
            raise RuntimeError(
                f"Pull request lookup failed: {response.status_code} - {response.text}"
            )
        result: dict[str, Any] = response.json()
        return result

    def list_pull_requests(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        per_page: int = 100,
    ) -> list[dict[str, Any]]:
        """Retrieve pull requests from a repository."""
        response = self._get(
            f"/repos/{owner}/{repo}/pulls",
            params={
                "state": state,
                "per_page": per_page,
                "sort": "updated",
                "direction": "desc",
            },
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"Pull request list lookup failed: {response.status_code} - {response.text}"
            )
        result: list[dict[str, Any]] = response.json()
        return result

    def list_pull_request_files(
        self,
        owner: str,
        repo: str,
        pull_number: int,
    ) -> list[dict[str, Any]]:
        """Retrieve files changed in a pull request."""
        response = self._get(
            f"/repos/{owner}/{repo}/pulls/{pull_number}/files",
            params={"per_page": 100},
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"Pull request files lookup failed: {response.status_code} - {response.text}"
            )
        result: list[dict[str, Any]] = response.json()
        return result

    def get_pull_request_diff(self, owner: str, repo: str, pull_number: int) -> str:
        """Retrieve the unified diff for a pull request."""
        response = self._get(
            f"/repos/{owner}/{repo}/pulls/{pull_number}",
            accept="application/vnd.github.diff",
            timeout=30.0,
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"Pull request diff lookup failed: {response.status_code} - {response.text}"
            )
        return response.text

    def find_prs_by_commit_sha(
        self,
        owner: str,
        repo: str,
        sha: str,
    ) -> list[dict[str, Any]]:
        """Find pull requests associated with a given commit SHA.

        Uses GitHub's commit-to-pulls endpoint first and falls back to checking
        recent pull requests whose `head.sha` matches `sha`.
        """
        response = self._get(f"/repos/{owner}/{repo}/commits/{sha}/pulls")
        if response.status_code == 200:
            associated: list[dict[str, Any]] = response.json()
            if associated:
                return associated
        elif response.status_code != 404:
            raise RuntimeError(
                f"Commit PR lookup failed: {response.status_code} - {response.text}"
            )

        pulls = self.list_pull_requests(owner, repo, state="all", per_page=100)
        return [pr for pr in pulls if pr.get("head", {}).get("sha") == sha]

    def list_workflow_runs(
        self,
        owner: str,
        repo: str,
        branch: str | None = None,
        status: str | None = None,
        per_page: int = 20,
    ) -> list[dict[str, Any]]:
        """Retrieve GitHub Actions workflow runs for a repository."""
        params: dict[str, Any] = {"per_page": per_page}
        if branch:
            params["branch"] = branch
        if status:
            params["status"] = status

        response = self._get(
            f"/repos/{owner}/{repo}/actions/runs",
            params=params,
            timeout=30.0,
        )
        if response.status_code != 200:
            raise RuntimeError(f"GitHub API error: {response.status_code} - {response.text}")
        data: dict[str, Any] = response.json()
        runs: list[dict[str, Any]] = data.get("workflow_runs", [])
        return runs

    def list_workflow_jobs(
        self,
        owner: str,
        repo: str,
        run_id: int,
    ) -> list[dict[str, Any]]:
        """Retrieve all jobs for a workflow run across all pages."""
        all_jobs: list[dict[str, Any]] = []
        page = 1

        while True:
            response = self._get(
                f"/repos/{owner}/{repo}/actions/runs/{run_id}/jobs",
                params={"per_page": 100, "page": page},
                timeout=30.0,
            )
            if response.status_code != 200:
                raise RuntimeError(f"GitHub API error: {response.status_code} - {response.text}")

            jobs: list[dict[str, Any]] = response.json().get("jobs", [])
            all_jobs.extend(jobs)
            if len(jobs) < 100:
                break
            page += 1

        return all_jobs

    def get_job_logs(self, owner: str, repo: str, job_id: int) -> str:
        """Download logs for a specific GitHub Actions job."""
        response = self._get(
            f"/repos/{owner}/{repo}/actions/jobs/{job_id}/logs",
            timeout=60.0,
            follow_redirects=True,
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"GitHub log download error: {response.status_code} - {response.text[:500]}"
            )
        return response.text
