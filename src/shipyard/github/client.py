# Communicate with GitHub REST APIs


"""GitHub REST API client."""

import httpx

GITHUB_API_URL = "https://api.github.com"


def get_app_info(jwt_token: str) -> dict:
    """Verify GitHub App authentication."""

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {jwt_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    response = httpx.get(
        f"{GITHUB_API_URL}/app",
        headers=headers,
        timeout=20,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"GitHub App verification failed: "
            f"{response.status_code} - {response.text}"
        )

    return response.json()


def list_app_installations(jwt_token: str) -> list[dict]:
    """Retrieve installations associated with this GitHub App."""

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {jwt_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    response = httpx.get(
        f"{GITHUB_API_URL}/app/installations",
        headers=headers,
        timeout=20,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Installation lookup failed: "
            f"{response.status_code} - {response.text}"
        )

    return response.json()


def create_installation_token(
    jwt_token: str,
    installation_id: int,
) -> dict:
    """Generate an installation access token."""

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {jwt_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    response = httpx.post(
        f"{GITHUB_API_URL}/app/installations/"
        f"{installation_id}/access_tokens",
        headers=headers,
        timeout=20,
    )

    if response.status_code != 201:
        raise RuntimeError(
            f"Installation token generation failed: "
            f"{response.status_code} - {response.text}"
        )

    return response.json()


def get_repository(
    access_token: str,
    owner: str,
    repo: str,
) -> dict:
    """Retrieve repository information from GitHub."""

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {access_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    response = httpx.get(
        f"{GITHUB_API_URL}/repos/{owner}/{repo}",
        headers=headers,
        timeout=20,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Repository lookup failed: "
            f"{response.status_code} - {response.text}"
        )

    return response.json()


def list_pull_requests(
    access_token: str,
    owner: str,
    repo: str,
    state: str = "open",
) -> list[dict]:
    """Retrieve pull requests from a GitHub repository."""

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {access_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    params = {
        "state": state,
        "per_page": 100,
        "sort": "updated",
        "direction": "desc",
    }

    response = httpx.get(
        f"{GITHUB_API_URL}/repos/{owner}/{repo}/pulls",
        headers=headers,
        params=params,
        timeout=20,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Pull request lookup failed: "
            f"{response.status_code} - {response.text}"
        )

    return response.json()


def list_pull_request_files(
    access_token: str,
    owner: str,
    repo: str,
    pull_number: int,
) -> list[dict]:
    """Retrieve files changed in a pull request."""

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {access_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    response = httpx.get(
        f"{GITHUB_API_URL}/repos/{owner}/{repo}/pulls/"
        f"{pull_number}/files",
        headers=headers,
        params={"per_page": 100},
        timeout=20,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Pull request files lookup failed: "
            f"{response.status_code} - {response.text}"
        )

    return response.json()


def get_pull_request_diff(
    access_token: str,
    owner: str,
    repo: str,
    pull_number: int,
) -> str:
    """Retrieve the unified diff for a pull request."""

    headers = {
        "Accept": "application/vnd.github.diff",
        "Authorization": f"Bearer {access_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    response = httpx.get(
        f"{GITHUB_API_URL}/repos/{owner}/{repo}/pulls/"
        f"{pull_number}",
        headers=headers,
        timeout=30,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Pull request diff lookup failed: "
            f"{response.status_code} - {response.text}"
        )

    return response.text
