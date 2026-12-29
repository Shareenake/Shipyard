"""Tests for GitHub webhook signature verification and POST /webhooks/github."""

import hashlib
import hmac
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from shipyard.github.webhooks import verify_signature
from shipyard.main import create_app
from shipyard.settings import get_settings

BODY = b'{"action": "opened"}'
SECRET = "test-webhook-secret"
GOOD = "sha256=" + hmac.new(b"secret", BODY, hashlib.sha256).hexdigest()


def _sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_correct_signature() -> None:
    assert verify_signature("secret", BODY, GOOD)


def test_rejects_bad_requests() -> None:
    assert not verify_signature("secret", BODY, None)
    assert not verify_signature("secret", BODY, "sha256=wrong")
    assert not verify_signature("other", BODY, GOOD)
    assert not verify_signature("secret", BODY + b" ", GOOD)
    assert not verify_signature("", BODY, GOOD)


@pytest.fixture
def webhook_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    settings = get_settings()
    monkeypatch.setattr(settings, "github_webhook_secret", SECRET)
    monkeypatch.setattr(settings, "event_storage_path", str(tmp_path / "recorded"))
    monkeypatch.setattr(settings, "audit_database_path", str(tmp_path / "audit.db"))
    monkeypatch.setattr(settings, "dry_run", True)
    return TestClient(create_app())


def test_webhook_rejects_invalid_signature_before_parsing_json(
    webhook_client: TestClient,
    tmp_path: Path,
) -> None:
    malformed = b"{not valid json"
    response = webhook_client.post(
        "/webhooks/github",
        content=malformed,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "bad-sig-1",
            "X-Hub-Signature-256": "sha256=invalid",
        },
    )
    assert response.status_code == 401
    recorded_dir = tmp_path / "recorded"
    assert not recorded_dir.exists() or list(recorded_dir.glob("*.json")) == []


def test_webhook_rejects_missing_signature(webhook_client: TestClient) -> None:
    response = webhook_client.post(
        "/webhooks/github",
        content=BODY,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "missing-sig-1",
        },
    )
    assert response.status_code == 401


def test_webhook_accepts_202_saves_payload_and_processes_in_background(
    webhook_client: TestClient,
    tmp_path: Path,
) -> None:
    payload = {
        "action": "opened",
        "repository": {"full_name": "acme/shipyard"},
        "pull_request": {"number": 7, "draft": False, "head": {"sha": "abc123"}},
        "sender": {"login": "octocat"},
    }
    raw = json.dumps(payload).encode("utf-8")

    with patch("shipyard.api.webhooks.handle_event") as mock_handle:
        response = webhook_client.post(
            "/webhooks/github",
            content=raw,
            headers={
                "Content-Type": "application/json",
                "X-GitHub-Event": "pull_request",
                "X-GitHub-Delivery": "delivery-001",
                "X-Hub-Signature-256": _sign(SECRET, raw),
            },
        )

    assert response.status_code == 202
    assert response.json() == {
        "status": "accepted",
        "event": "pull_request",
        "delivery_id": "delivery-001",
    }

    saved = tmp_path / "recorded" / "delivery-001.json"
    assert saved.exists()
    envelope = json.loads(saved.read_text(encoding="utf-8"))
    assert envelope["delivery_id"] == "delivery-001"
    assert envelope["event_type"] == "pull_request"
    assert envelope["payload"] == payload

    mock_handle.assert_called_once_with(
        "delivery-001",
        "pull_request",
        payload,
        dry_run=True,
    )


def test_webhook_rejects_missing_delivery_header(webhook_client: TestClient) -> None:
    response = webhook_client.post(
        "/webhooks/github",
        content=BODY,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": _sign(SECRET, BODY),
        },
    )
    assert response.status_code == 400
