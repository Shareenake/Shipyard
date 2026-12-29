"""Action executor — the sole module allowed to import GitHubWriteClient."""

from typing import Any

from shipyard.github.write_client import GitHubWriteClient


class ActionExecutor:
    """Executes approved GitHub mutations, honoring dry-run mode."""

    def __init__(
        self,
        write_client: GitHubWriteClient | None = None,
        *,
        dry_run: bool = False,
    ) -> None:
        self._write_client = write_client
        self._dry_run = dry_run

    def _client(self) -> GitHubWriteClient:
        if self._write_client is None:
            self._write_client = GitHubWriteClient()
        return self._write_client

    def post_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
    ) -> dict[str, Any]:
        """Post a comment on a PR/issue unless running in dry-run mode."""
        if self._dry_run:
            return {
                "status": "dry_run",
                "action": "post_comment",
                "repo": f"{owner}/{repo}",
                "issue_number": issue_number,
            }
        return self._client().create_issue_comment(owner, repo, issue_number, body)
