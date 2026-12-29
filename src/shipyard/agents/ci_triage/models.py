
from typing import Literal

from pydantic import BaseModel, Field

# 1. GitHub Actions Step

class GitHubStep(BaseModel):
    name: str
    number: int
    status: str | None = None
    conclusion: str | None = None
    started_at: str | None = None
    completed_at: str | None = None

# 2. GitHub Actions Job

class GitHubJob(BaseModel):
    id: int
    name: str
    status: str
    conclusion: str | None = None
    steps: list[GitHubStep] = Field(default_factory=list)
    html_url: str | None = None
    run_id: int | None = None
    head_sha: str | None = None

# 3. Failed Job Investigation Context

class FailedJobContext(BaseModel):
    job: GitHubJob
    failed_step: GitHubStep
    log_text: str | None = None
    changed_files: list[str] = Field(default_factory=list)

# 4. Proposed Action

class ProposedAction(BaseModel):
    action: Literal[
        "label",
        "comment",
        "rerun_once",
        "hand_off_to_review",
        "needs_human_triage",
    ]

    label: str | None = None
    comment: str | None = None
    reason: str

# 5. Final CI Triage Result

class CITriageResult(BaseModel):
    failing_job: str
    failing_step: str

    category: Literal[
        "code_bug",
        "flaky_test",
        "dependency",
        "lint",
        "infra_config",
        "unknown",
    ]

    confidence: float = Field(ge=0.0, le=1.0)

    root_cause: str

    evidence_lines: list[str] = Field(default_factory=list)

    suspected_file: str | None = None
    suspected_line: int | None = None

    suggested_fix: str

    proposed_actions: list[ProposedAction] = Field(
        default_factory=list
    )
