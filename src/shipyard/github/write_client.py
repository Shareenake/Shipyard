"""Write-only GitHub REST API client.

This module must ONLY be imported by `shipyard.actions.executor` so that all
repository mutations pass through policy/approval/dry-run guards.
"""

from typing import Any

import httpx

from shipyard.github.auth import GITHUB_API_URL, GitHubAppAuth


class GitHubWriteClient:
    """Executes mutating calls against the GitHub REST API."""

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

    def _headers(self) -> dict[str, str]:
        return {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self._get_token()}",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _post(self, path: str, json_body: dict[str, Any]) -> httpx.Response:
        url = f"{self._api_url}{path}"
        client = self._http_client or httpx
        return client.post(
            url,
            headers=self._headers(),
            json=json_body,
            timeout=20.0,
        )

    def create_issue_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
    ) -> dict[str, Any]:
        """Post a comment on an issue or pull request."""
        response = self._post(
            f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
            {"body": body},
        )
        if response.status_code != 201:
            raise RuntimeError(
                f"Failed to create comment: {response.status_code} - {response.text}"
            )
        result: dict[str, Any] = response.json()
        return result

    def create_pull_request_review(
        self,
        owner: str,
        repo: str,
        pull_number: int,
        body: str,
        event: str = "COMMENT",
        comments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Submit a review on a pull request."""
        payload: dict[str, Any] = {"body": body, "event": event}
        if comments:
            payload["comments"] = comments
        response = self._post(
            f"/repos/{owner}/{repo}/pulls/{pull_number}/reviews",
            payload,
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"Failed to create PR review: {response.status_code} - {response.text}"
            )
        result: dict[str, Any] = response.json()
        return result

    def add_labels(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        labels: list[str],
    ) -> list[dict[str, Any]]:
        """Add labels to an issue or pull request."""
        response = self._post(
            f"/repos/{owner}/{repo}/issues/{issue_number}/labels",
            {"labels": labels},
        )
        if response.status_code != 200:
            raise RuntimeError(
                f"Failed to add labels: {response.status_code} - {response.text}"
            )
        result: list[dict[str, Any]] = response.json()
        return result

    def create_check_run(
        self,
        owner: str,
        repo: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Create a check run for a commit SHA."""
        response = self._post(f"/repos/{owner}/{repo}/check-runs", payload)
        if response.status_code != 201:
            raise RuntimeError(
                f"Failed to create check run: {response.status_code} - {response.text}"
            )
        result: dict[str, Any] = response.json()
        return result
