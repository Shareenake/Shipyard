"""Normalized and recorded event data models."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

EventKind = Literal["pull_request", "workflow_run"]
EventStatus = Literal["processed", "ignored", "duplicate", "dry_run"]


class NormalizedEvent(BaseModel):
    """Minimal canonical record produced from raw GitHub webhook payloads."""

    delivery_id: str
    kind: EventKind
    action: str
    repo: str
    pr_number: int | None = None
    head_sha: str
    run_id: int | None = None
    run_attempt: int | None = None
    conclusion: str | None = None
    sender: str | None = None


class RecordedEvent(BaseModel):
    """Envelope written to `events/recorded/<delivery_id>.json`."""

    delivery_id: str
    event_type: str
    received_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    payload: dict[str, Any]


class EventResult(BaseModel):
    """Outcome returned by `handle_event()`."""

    delivery_id: str
    status: EventStatus
    event: NormalizedEvent | None = None
    reason: str = ""
