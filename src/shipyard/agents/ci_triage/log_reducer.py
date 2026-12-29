
import re
from dataclasses import dataclass


ANSI_PATTERN = re.compile(
    r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])"
)

TIMESTAMP_PATTERNS = [
    re.compile(
        r"^\s*\d{4}-\d{2}-\d{2}[T ]"
        r"\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?\s*"
    ),
    re.compile(
        r"^\s*\d{2}:\d{2}:\d{2}(?:\.\d+)?\s*"
    ),
]

ERROR_PATTERNS = [
    re.compile(r"\bERROR\b", re.IGNORECASE),
    re.compile(r"\bFAILED\b", re.IGNORECASE),
    re.compile(r"\bFAILURE\b", re.IGNORECASE),
    re.compile(r"\bTraceback\b", re.IGNORECASE),
    re.compile(r"##\[error\]", re.IGNORECASE),
    re.compile(r"^\s*E\s+", re.IGNORECASE),
    re.compile(r"\bException\b", re.IGNORECASE),
    re.compile(r"\bAssertionError\b", re.IGNORECASE),
    re.compile(r"\bModuleNotFoundError\b", re.IGNORECASE),
    re.compile(r"\bImportError\b", re.IGNORECASE),
    re.compile(r"\bresolver was not found\b", re.IGNORECASE),
    re.compile(r"\bsyntax error\b", re.IGNORECASE),
    re.compile(r"\bexit code\b", re.IGNORECASE),
]


@dataclass
class ReducedLog:
    text: str
    original_line_count: int
    retained_line_count: int
    removed_line_count: int


def _clean_line(line: str) -> str:
    """Remove ANSI formatting and leading timestamps."""

    line = ANSI_PATTERN.sub("", line)

    for pattern in TIMESTAMP_PATTERNS:
        line = pattern.sub("", line)

    return line.rstrip()


def _is_error_line(line: str) -> bool:
    """Check whether a line contains a known failure marker."""

    return any(
        pattern.search(line)
        for pattern in ERROR_PATTERNS
    )


def _get_relevant_indices(
    lines: list[str],
    context_lines: int,
) -> list[int]:
    """Find errors and their surrounding context."""

    error_indices = [
        index
        for index, line in enumerate(lines)
        if _is_error_line(line)
    ]

    relevant_indices = set()

    for error_index in error_indices:
        start = max(0, error_index - context_lines)
        end = min(
            len(lines),
            error_index + context_lines + 1,
        )

        relevant_indices.update(range(start, end))

    return sorted(relevant_indices)


def reduce_log(
    log_text: str,
    max_lines: int = 100,
    context_lines: int = 3,
) -> ReducedLog:
    """
    Reduce a GitHub Actions log to useful diagnostic lines.

    - Remove ANSI colour codes.
    - Remove leading timestamps.
    - Find error-related lines.
    - Retain surrounding context.
    - Enforce a maximum line count.
    - Return reduction statistics.
    """

    if max_lines < 1:
        raise ValueError("max_lines must be at least 1")

    if context_lines < 0:
        raise ValueError("context_lines cannot be negative")

    raw_lines = log_text.splitlines()
    original_count = len(raw_lines)

    if not raw_lines:
        return ReducedLog(
            text="",
            original_line_count=0,
            retained_line_count=0,
            removed_line_count=0,
        )

    cleaned_lines = [
        _clean_line(line)
        for line in raw_lines
    ]

    relevant_indices = _get_relevant_indices(
        cleaned_lines,
        context_lines,
    )

    if relevant_indices:
        selected_lines = [
            cleaned_lines[index]
            for index in relevant_indices
        ]
    else:
        # Preserve the last lines when no error marker exists.
        selected_lines = cleaned_lines[-max_lines:]

    # Enforce the output limit.
    selected_lines = selected_lines[:max_lines]

    retained_count = len(selected_lines)

    return ReducedLog(
        text="\n".join(selected_lines),
        original_line_count=original_count,
        retained_line_count=retained_count,
        removed_line_count=original_count - retained_count,
    )
