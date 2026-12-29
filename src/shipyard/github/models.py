"""Structured GitHub API models."""

from pydantic import BaseModel


class PullRequestRef(BaseModel):
    """Lightweight pull request reference returned by read helpers."""

    number: int
    head_sha: str
    title: str = ""
    draft: bool = False
    state: str = "open"
    html_url: str = ""
