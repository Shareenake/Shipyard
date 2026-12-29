"""Tests for event normalization, replay, CLI commands, and write-client isolation."""

import ast
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from shipyard.cli import cli
from shipyard.events.normalizer import normalize_event
from shipyard.events.recorder import record_event
from shipyard.events.replay import replay_directory, replay_file, run_for_pr

runner = CliRunner()


def _pr_payload(
    *,
    action: str = "opened",
    number: int = 12,
    head_sha: str = "abc123def456",
    draft: bool = False,
    sender: str = "octocat",
) -> dict:
    return {
        "action": action,
        "repository": {"full_name": "acme/shipyard"},
        "pull_request": {
            "number": number,
            "draft": draft,
            "head": {"sha": head_sha},
            "user": {"login": sender},
        },
        "sender": {"login": sender},
    }


def _workflow_payload(
    *,
    action: str = "completed",
    run_id: int = 500,
    attempt: int = 2,
    conclusion: str = "failure",
    head_sha: str = "deadbeef1234",
    pull_requests: list[dict] | None = None,
    sender: str = "octocat",
) -> dict:
    return {
        "action": action,
        "repository": {"full_name": "acme/shipyard"},
        "workflow_run": {
            "id": run_id,
            "run_attempt": attempt,
            "conclusion": conclusion,
            "head_sha": head_sha,
            "pull_requests": [] if pull_requests is None else pull_requests,
        },
        "sender": {"login": sender},
    }


@pytest.mark.parametrize("action", ["opened", "synchronize", "reopened", "ready_for_review"])
def test_normalize_supported_pr_actions(action: str) -> None:
    event = normalize_event(
        "d-pr",
        "pull_request",
        _pr_payload(action=action),
        bot_login="shipyard-bot-agent[bot]",
    )
    assert event is not None
    assert event.delivery_id == "d-pr"
    assert event.kind == "pull_request"
    assert event.action == action
    assert event.repo == "acme/shipyard"
    assert event.pr_number == 12
    assert event.head_sha == "abc123def456"


def test_normalize_ignores_unsupported_draft_and_bot_events() -> None:
    assert normalize_event("d1", "pull_request", _pr_payload(action="closed")) is None
    assert normalize_event("d2", "pull_request", _pr_payload(draft=True)) is None
    assert (
        normalize_event(
            "d3",
            "pull_request",
            _pr_payload(sender="shipyard-bot-agent[bot]"),
            bot_login="shipyard-bot-agent[bot]",
        )
        is None
    )
    assert normalize_event("d4", "workflow_run", _workflow_payload(action="requested")) is None
    assert normalize_event("d5", "push", {"ref": "refs/heads/main"}) is None


def test_normalize_workflow_run_uses_linked_pr() -> None:
    event = normalize_event(
        "d-wf-1",
        "workflow_run",
        _workflow_payload(pull_requests=[{"number": 9}]),
    )
    assert event is not None
    assert event.kind == "workflow_run"
    assert event.pr_number == 9
    assert event.run_id == 500
    assert event.run_attempt == 2
    assert event.conclusion == "failure"


def test_normalize_workflow_run_finds_pr_by_head_sha() -> None:
    read_client = MagicMock()
    read_client.find_prs_by_commit_sha.return_value = [{"number": 77}]

    event = normalize_event(
        "d-wf-2",
        "workflow_run",
        _workflow_payload(pull_requests=[], head_sha="cafebabe"),
        read_client=read_client,
    )
    assert event is not None
    assert event.pr_number == 77
    read_client.find_prs_by_commit_sha.assert_called_once_with("acme", "shipyard", "cafebabe")


def test_replay_file_and_directory(tmp_path: Path) -> None:
    f1 = record_event("001", "pull_request", _pr_payload(number=1), storage_dir=tmp_path)
    record_event("002", "pull_request", _pr_payload(draft=True), storage_dir=tmp_path)

    single = replay_file(f1, dry_run=True, bot_login="shipyard-bot-agent[bot]")
    assert single.status == "dry_run"
    assert single.event is not None
    assert single.event.pr_number == 1

    all_results = replay_directory(tmp_path, dry_run=True, bot_login="shipyard-bot-agent[bot]")
    assert [r.status for r in all_results] == ["dry_run", "ignored"]


def test_run_for_pr_calls_handle_event() -> None:
    read_client = MagicMock()
    read_client.get_pull_request.return_value = {
        "number": 12,
        "draft": False,
        "head": {"sha": "1234567890abcdef"},
        "user": {"login": "octocat"},
    }

    result = run_for_pr(
        12,
        owner="acme",
        repo="shipyard",
        dry_run=True,
        read_client=read_client,
        bot_login="shipyard-bot-agent[bot]",
    )
    assert result.status == "dry_run"
    assert result.event is not None
    assert result.event.pr_number == 12
    assert result.event.repo == "acme/shipyard"


def test_cli_replay_and_replay_dir_and_run(tmp_path: Path) -> None:
    event_file = record_event("cli-1", "pull_request", _pr_payload(number=12), storage_dir=tmp_path)

    res_replay = runner.invoke(cli, ["replay", str(event_file), "--dry-run"])
    assert res_replay.exit_code == 0
    assert "dry_run" in res_replay.stdout

    res_dir = runner.invoke(cli, ["replay-dir", str(tmp_path), "--dry-run"])
    assert res_dir.exit_code == 0
    assert "cli-1" in res_dir.stdout

    fake_client = MagicMock()
    fake_client.get_pull_request.return_value = {
        "number": 12,
        "draft": False,
        "head": {"sha": "abcdef123456"},
        "user": {"login": "octocat"},
    }
    with patch("shipyard.events.replay.GitHubReadClient", return_value=fake_client):
        res_run = runner.invoke(
            cli,
            ["run", "--pr", "12", "--owner", "acme", "--repo", "shipyard", "--dry-run"],
        )
    assert res_run.exit_code == 0
    assert "pr=12" in res_run.stdout


def test_only_executor_imports_github_write_client() -> None:
    src_root = Path(__file__).resolve().parents[1] / "src" / "shipyard"
    allowed = src_root / "actions" / "executor.py"
    offenders: list[Path] = []

    for py_file in src_root.rglob("*.py"):
        if py_file.name == "write_client.py":
            continue
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                if any("write_client" in alias.name for alias in node.names):
                    if py_file != allowed:
                        offenders.append(py_file)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                imported = {alias.name for alias in node.names}
                if "write_client" in module or "GitHubWriteClient" in imported:
                    if py_file != allowed:
                        offenders.append(py_file)

    assert offenders == [], f"Unexpected write client imports: {offenders}"
