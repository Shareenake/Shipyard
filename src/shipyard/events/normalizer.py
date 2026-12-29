"""Normalize raw GitHub webhook payloads into canonical event records."""

from typing import Any

from shipyard.events.models import NormalizedEvent
from shipyard.github.read_client import GitHubReadClient

SUPPORTED_PR_ACTIONS: frozenset[str] = frozenset(
    {"opened", "synchronize", "reopened", "ready_for_review"}
)
SUPPORTED_WORKFLOW_ACTIONS: frozenset[str] = frozenset({"completed"})


def _extract_sender(payload: dict[str, Any], event_type: str) -> str | None:
    sender = payload.get("sender")
    if isinstance(sender, dict) and sender.get("login"):
        return str(sender["login"])

    if event_type == "workflow_run":
        actor = payload.get("workflow_run", {}).get("actor")
        if isinstance(actor, dict) and actor.get("login"):
            return str(actor["login"])

    return None


def _is_own_event(sender: str | None, bot_login: str) -> bool:
    if not sender or not bot_login:
        return False
    return sender.lower() == bot_login.lower()


def _resolve_pr_number_from_sha(
    repo_full_name: str,
    head_sha: str,
    read_client: GitHubReadClient | None,
) -> int | None:
    if not read_client or not head_sha or "/" not in repo_full_name:
        return None
    owner, repo = repo_full_name.split("/", 1)
    prs = read_client.find_prs_by_commit_sha(owner, repo, head_sha)
    if not prs:
        return None
    number = prs[0].get("number")
    return int(number) if number is not None else None


def normalize_event(
    delivery_id: str,
    event_type: str,
    payload: dict[str, Any],
    *,
    bot_login: str = "",
    read_client: GitHubReadClient | None = None,
) -> NormalizedEvent | None:
    """Convert a raw GitHub webhook payload into a `NormalizedEvent`.

    Returns `None` for unsupported events/actions, draft pull requests, and
    events emitted by Shipyard's own bot account.
    """
    sender = _extract_sender(payload, event_type)
    if _is_own_event(sender, bot_login):
        return None

    action = str(payload.get("action") or "")
    repo = str(payload.get("repository", {}).get("full_name") or "")

    if event_type == "pull_request":
        if action not in SUPPORTED_PR_ACTIONS:
            return None
        pr = payload.get("pull_request")
        if not isinstance(pr, dict) or pr.get("draft"):
            return None

        head_sha = str(pr.get("head", {}).get("sha") or "")
        raw_pr_number = pr.get("number")
        return NormalizedEvent(
            delivery_id=delivery_id,
            kind="pull_request",
            action=action,
            repo=repo,
            pr_number=int(raw_pr_number) if raw_pr_number is not None else None,
            head_sha=head_sha,
            sender=sender,
        )

    if event_type == "workflow_run":
        if action not in SUPPORTED_WORKFLOW_ACTIONS:
            return None
        run = payload.get("workflow_run")
        if not isinstance(run, dict):
            return None

        head_sha = str(run.get("head_sha") or "")
        linked_prs = run.get("pull_requests") or []
        pr_number: int | None = None
        if isinstance(linked_prs, list) and linked_prs:
            first_pr = linked_prs[0]
            if isinstance(first_pr, dict) and first_pr.get("number") is not None:
                pr_number = int(first_pr["number"])

        if pr_number is None:
            pr_number = _resolve_pr_number_from_sha(repo, head_sha, read_client)

        run_id = run.get("id")
        run_attempt = run.get("run_attempt")
        conclusion = run.get("conclusion")
        return NormalizedEvent(
            delivery_id=delivery_id,
            kind="workflow_run",
            action=action,
            repo=repo,
            pr_number=pr_number,
            head_sha=head_sha,
            run_id=int(run_id) if run_id is not None else None,
            run_attempt=int(run_attempt) if run_attempt is not None else None,
            conclusion=str(conclusion) if conclusion is not None else None,
            sender=sender,
        )

    return None
