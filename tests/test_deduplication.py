"""Tests for duplicate delivery handling."""

import hashlib
import hmac
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from shipyard.events.deduplicator import DeliveryDeduplicator
from shipyard.events.repository import EventRepository
from shipyard.main import create_app
from shipyard.settings import get_settings


def test_deduplicator_marks_and_detects_duplicates(tmp_path: Path) -> None:
    dedup = DeliveryDeduplicator(db_path=tmp_path / "audit.db")

    assert not dedup.is_seen("d-1")
    assert dedup.mark_seen("d-1", "pull_request") is True
    assert dedup.is_seen("d-1")
    assert dedup.mark_seen("d-1", "pull_request") is False


def test_event_repository_does_not_overwrite_duplicate(tmp_path: Path) -> None:
    repo = EventRepository(storage_dir=tmp_path / "recorded", db_path=tmp_path / "audit.db")
    first = repo.save_if_new("d-dup", "pull_request", {"action": "opened"})
    second = repo.save_if_new("d-dup", "pull_request", {"action": "closed"})

    assert first is not None
    assert second is None
    saved = json.loads(first.read_text(encoding="utf-8"))
    assert saved["payload"]["action"] == "opened"


def test_webhook_skips_duplicate_delivery(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "dup-secret"
    settings = get_settings()
    monkeypatch.setattr(settings, "github_webhook_secret", secret)
    monkeypatch.setattr(settings, "event_storage_path", str(tmp_path / "recorded"))
    monkeypatch.setattr(settings, "audit_database_path", str(tmp_path / "audit.db"))
    monkeypatch.setattr(settings, "dry_run", True)

    client = TestClient(create_app())
    raw = json.dumps(
        {
            "action": "opened",
            "repository": {"full_name": "acme/shipyard"},
            "pull_request": {"number": 1, "draft": False, "head": {"sha": "aaa111"}},
            "sender": {"login": "octocat"},
        }
    ).encode("utf-8")
    sig = "sha256=" + hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-GitHub-Event": "pull_request",
        "X-GitHub-Delivery": "same-delivery-id",
        "X-Hub-Signature-256": sig,
    }

    with patch("shipyard.api.webhooks.handle_event") as mock_handle:
        first = client.post("/webhooks/github", content=raw, headers=headers)
        second = client.post("/webhooks/github", content=raw, headers=headers)

    assert first.status_code == 202
    assert first.json()["status"] == "accepted"
    assert second.status_code == 202
    assert second.json()["status"] == "duplicate"
    mock_handle.assert_called_once()
