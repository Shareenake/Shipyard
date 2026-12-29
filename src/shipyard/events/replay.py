"""Replay recorded webhook events or synthesize a run from a live PR."""

from pathlib import Path
from typing import Any

from shipyard.events.handler import handle_event
from shipyard.events.models import EventResult
from shipyard.events.recorder import load_recorded_event
from shipyard.github.read_client import GitHubReadClient
from shipyard.settings import get_settings


def replay_file(
    path: str | Path,
    *,
    dry_run: bool = True,
    read_client: GitHubReadClient | None = None,
    bot_login: str | None = None,
) -> EventResult:
    """Load one recorded JSON file and route it through `handle_event()`."""
    recorded = load_recorded_event(path)
    return handle_event(
        recorded.delivery_id,
        recorded.event_type,
        recorded.payload,
        dry_run=dry_run,
        read_client=read_client,
        bot_login=bot_login,
    )


def replay_directory(
    directory: str | Path,
    *,
    dry_run: bool = True,
    read_client: GitHubReadClient | None = None,
    bot_login: str | None = None,
) -> list[EventResult]:
    """Replay all recorded `*.json` event files in sorted order."""
    dir_path = Path(directory)
    if not dir_path.is_dir():
        raise FileNotFoundError(f"Recorded events directory not found: {dir_path}")

    results: list[EventResult] = []
    for file_path in sorted(dir_path.glob("*.json")):
        results.append(
            replay_file(
                file_path,
                dry_run=dry_run,
                read_client=read_client,
                bot_login=bot_login,
            )
        )
    return results


def build_pr_event_payload(
    pr: dict[str, Any],
    *,
    repo_full_name: str,
    action: str = "synchronize",
) -> dict[str, Any]:
    """Build a GitHub-shaped `pull_request` payload from a REST API PR dict."""
    return {
        "action": action,
        "repository": {"full_name": repo_full_name},
        "pull_request": pr,
        "sender": pr.get("user") or {},
    }


def run_for_pr(
    pr_number: int,
    *,
    owner: str | None = None,
    repo: str | None = None,
    dry_run: bool = True,
    read_client: GitHubReadClient | None = None,
    bot_login: str | None = None,
) -> EventResult:
    """Fetch a PR from GitHub and pass it through `handle_event()`."""
    settings = get_settings()
    resolved_owner = owner or settings.github_repo_owner
    resolved_repo = repo or settings.github_repo_name
    if not resolved_owner or not resolved_repo:
        raise ValueError(
            "Repository owner and name are required "
            "(set GITHUB_REPO_OWNER/GITHUB_REPO_NAME or pass --owner/--repo)."
        )

    client = read_client or GitHubReadClient()
    pr = client.get_pull_request(resolved_owner, resolved_repo, pr_number)
    repo_full_name = f"{resolved_owner}/{resolved_repo}"
    payload = build_pr_event_payload(pr, repo_full_name=repo_full_name)
    head_sha = str(pr.get("head", {}).get("sha") or "unknown")[:12]
    delivery_id = f"cli-pr-{pr_number}-{head_sha}"

    return handle_event(
        delivery_id,
        "pull_request",
        payload,
        dry_run=dry_run,
        read_client=client,
        bot_login=bot_login,
    )
