"""Tests for CI log reduction."""


from shipyard.agents.ci_triage.log_reducer import reduce_log


def test_removes_timestamps_and_ansi_codes():
    log = (
        "\x1b[31m2026-12-28 10:00:01 ERROR: "
        "Something failed\x1b[0m\n"
        "2026-12-28 10:00:02 Workflow completed"
    )

    result = reduce_log(log, context_lines=1)

    assert "\x1b[31m" not in result.text
    assert "2026-12-28 10:00:01" not in result.text
    assert "ERROR: Something failed" in result.text


def test_keeps_error_lines_and_surrounding_context():
    log = "\n".join([
        "Starting workflow",
        "Checking out repository",
        "Installing dependencies",
        "Running tests",
        "Test calculate_total FAILED",
        "E       assert 100 == 120",
        "AssertionError: Expected 120",
        "Uploading artifacts",
        "Workflow completed with failure",
    ])

    result = reduce_log(log, context_lines=2)

    assert "Running tests" in result.text
    assert "Test calculate_total FAILED" in result.text
    assert "AssertionError: Expected 120" in result.text


def test_respects_max_lines():
    log = "\n".join([
        "Starting workflow",
        "Running tests",
        "ERROR: Test failed",
        "AssertionError: Invalid result",
        "Uploading artifacts",
        "Workflow failed",
    ])

    result = reduce_log(
        log,
        max_lines=3,
        context_lines=2,
    )

    assert result.retained_line_count <= 3
    assert len(result.text.splitlines()) <= 3


def test_keeps_last_lines_when_no_error_marker_exists():
    log = "\n".join([
        "Starting workflow",
        "Checking out repository",
        "Installing dependencies",
        "Running build",
        "Finishing workflow",
    ])

    result = reduce_log(log, max_lines=2)

    assert result.retained_line_count == 2
    assert "Running build" in result.text
    assert "Finishing workflow" in result.text


def test_empty_log():
    result = reduce_log("")

    assert result.text == ""
    assert result.original_line_count == 0
    assert result.retained_line_count == 0
    assert result.removed_line_count == 0
