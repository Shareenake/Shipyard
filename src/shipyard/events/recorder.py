"""Atomic recording and loading of raw GitHub webhook payloads."""

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from shipyard.events.models import RecordedEvent
from shipyard.settings import get_settings

_SAFE_DELIVERY_ID = re.compile(r"^[A-Za-z0-9._-]+$")


def sanitize_delivery_id(delivery_id: str) -> str:
    """Validate and return a filename-safe delivery ID."""
    cleaned = delivery_id.strip()
    if not cleaned or cleaned in {".", ".."} or not _SAFE_DELIVERY_ID.match(cleaned):
        raise ValueError(f"Unsafe or empty delivery ID: {delivery_id!r}")
    return cleaned


def record_event(
    delivery_id: str,
    event_type: str,
    payload: dict[str, Any],
    *,
    storage_dir: str | Path | None = None,
) -> Path:
    """Persist a webhook event envelope atomically under `events/recorded/`."""
    safe_id = sanitize_delivery_id(delivery_id)
    target_dir = Path(storage_dir if storage_dir is not None else get_settings().event_storage_path)
    target_dir.mkdir(parents=True, exist_ok=True)

    envelope = RecordedEvent(
        delivery_id=safe_id,
        event_type=event_type,
        payload=payload,
    )
    target_path = target_dir / f"{safe_id}.json"

    fd, tmp_name = tempfile.mkstemp(prefix=f".{safe_id}.", suffix=".tmp", dir=target_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(envelope.model_dump(mode="json"), tmp_file, indent=2)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_name, target_path)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise

    return target_path


def _infer_event_type(payload: dict[str, Any]) -> str:
    if "workflow_run" in payload:
        return "workflow_run"
    if "pull_request" in payload:
        return "pull_request"
    return "unknown"


def load_recorded_event(path: str | Path) -> RecordedEvent:
    """Load a recorded envelope JSON file (or a raw GitHub payload JSON file)."""
    file_path = Path(path)
    raw = json.loads(file_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Recorded event must be a JSON object: {file_path}")

    if "payload" in raw and isinstance(raw["payload"], dict) and "event_type" in raw:
        return RecordedEvent.model_validate(raw)

    return RecordedEvent(
        delivery_id=file_path.stem,
        event_type=_infer_event_type(raw),
        payload=raw,
    )
