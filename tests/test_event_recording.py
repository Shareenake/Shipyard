"""Tests for recording and loading webhook events."""

import json
from pathlib import Path

import pytest

from shipyard.events.recorder import load_recorded_event, record_event, sanitize_delivery_id


def test_record_and_load_envelope(tmp_path: Path) -> None:
    payload = {
        "action": "opened",
        "repository": {"full_name": "acme/shipyard"},
        "pull_request": {"number": 42, "draft": False, "head": {"sha": "deadbeef"}},
    }
    saved_path = record_event("deliv-42", "pull_request", payload, storage_dir=tmp_path)

    assert saved_path == tmp_path / "deliv-42.json"
    assert saved_path.exists()

    loaded = load_recorded_event(saved_path)
    assert loaded.delivery_id == "deliv-42"
    assert loaded.event_type == "pull_request"
    assert loaded.payload == payload


def test_load_raw_payload_infers_event_type(tmp_path: Path) -> None:
    raw_file = tmp_path / "legacy-run.json"
    raw_payload = {
        "action": "completed",
        "workflow_run": {"id": 99, "head_sha": "abc", "conclusion": "failure"},
    }
    raw_file.write_text(json.dumps(raw_payload), encoding="utf-8")

    loaded = load_recorded_event(raw_file)
    assert loaded.delivery_id == "legacy-run"
    assert loaded.event_type == "workflow_run"
    assert loaded.payload == raw_payload


@pytest.mark.parametrize("bad_id", ["", "   ", ".", "..", "../escape", "a/b", "a\\b"])
def test_sanitize_delivery_id_rejects_unsafe_values(bad_id: str) -> None:
    with pytest.raises(ValueError):
        sanitize_delivery_id(bad_id)
