"""Shared event handler called by both the webhook route and the replay CLI."""

import logging
from typing import Any

from shipyard.events.models import EventResult
from shipyard.events.normalizer import normalize_event
from shipyard.github.read_client import GitHubReadClient
from shipyard.settings import get_settings

logger = logging.getLogger(__name__)


def _needs_pr_lookup(event_type: str, payload: dict[str, Any]) -> bool:
    if event_type != "workflow_run" or payload.get("action") != "completed":
        return False
    run = payload.get("workflow_run")
    if not isinstance(run, dict):
        return False
    linked_prs = run.get("pull_requests") or []
    return not linked_prs and bool(run.get("head_sha"))


def handle_event(
    delivery_id: str,
    event_type: str,
    payload: dict[str, Any],
    *,
    dry_run: bool = False,
    read_client: GitHubReadClient | None = None,
    bot_login: str | None = None,
) -> EventResult:
    """Normalize and process a single GitHub event.

    Both `POST /webhooks/github` (in a background task) and the CLI commands
    (`replay`, `replay-dir`, `run`) call this function.
    """
    settings = get_settings()
    resolved_bot = settings.github_bot_login if bot_login is None else bot_login
    client = read_client
    if client is None and _needs_pr_lookup(event_type, payload):
        client = GitHubReadClient()

    event = normalize_event(
        delivery_id,
        event_type,
        payload,
        bot_login=resolved_bot,
        read_client=client,
    )
    if event is None:
        logger.info("Ignoring event delivery_id=%s type=%s", delivery_id, event_type)
        return EventResult(
            delivery_id=delivery_id,
            status="ignored",
            reason=f"Unsupported, draft, or bot-originated {event_type} event",
        )

    if dry_run:
        logger.info(
            "Dry-run event delivery_id=%s kind=%s repo=%s pr=%s sha=%s",
            event.delivery_id,
            event.kind,
            event.repo,
            event.pr_number,
            event.head_sha,
        )
        return EventResult(
            delivery_id=delivery_id,
            status="dry_run",
            event=event,
            reason="dry-run mode enabled",
        )

    logger.info(
        "Processed event delivery_id=%s kind=%s repo=%s pr=%s sha=%s",
        event.delivery_id,
        event.kind,
        event.repo,
        event.pr_number,
        event.head_sha,
    )
    return EventResult(
        delivery_id=delivery_id,
        status="processed",
        event=event,
        reason="event normalized and handled",
    )
