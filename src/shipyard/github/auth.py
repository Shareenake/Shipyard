"""GitHub App authentication utilities."""

import time
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import jwt

from shipyard.settings import get_settings

GITHUB_API_URL = "https://api.github.com"
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _jwt_headers(jwt_token: str) -> dict[str, str]:
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {jwt_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def generate_app_jwt() -> str:
    """Generate a short-lived JWT for authenticating as the GitHub App."""
    settings = get_settings()
    issuer = settings.github_client_id or settings.github_app_id
    if not issuer:
        raise ValueError("GITHUB_CLIENT_ID or GITHUB_APP_ID is not configured.")

    private_key_path = Path(settings.github_private_key_path)
    if not private_key_path.is_absolute():
        private_key_path = PROJECT_ROOT / private_key_path

    if not private_key_path.exists():
        raise FileNotFoundError(f"GitHub private key not found: {private_key_path}")

    private_key = private_key_path.read_bytes()
    now = int(time.time())
    payload = {
        "iat": now - 60,
        "exp": now + 540,
        "iss": issuer,
    }
    return str(jwt.encode(payload, private_key, algorithm="RS256"))


def get_app_info(jwt_token: str) -> dict[str, Any]:
    """Verify GitHub App authentication and return app metadata."""
    response = httpx.get(
        f"{GITHUB_API_URL}/app",
        headers=_jwt_headers(jwt_token),
        timeout=20.0,
    )
    if response.status_code != 200:
        raise RuntimeError(
            f"GitHub App verification failed: {response.status_code} - {response.text}"
        )
    result: dict[str, Any] = response.json()
    return result


def list_app_installations(jwt_token: str) -> list[dict[str, Any]]:
    """Retrieve installations associated with this GitHub App."""
    response = httpx.get(
        f"{GITHUB_API_URL}/app/installations",
        headers=_jwt_headers(jwt_token),
        timeout=20.0,
    )
    if response.status_code != 200:
        raise RuntimeError(
            f"Installation lookup failed: {response.status_code} - {response.text}"
        )
    result: list[dict[str, Any]] = response.json()
    return result


def create_installation_token(
    jwt_token: str,
    installation_id: int,
) -> dict[str, Any]:
    """Generate an installation access token."""
    response = httpx.post(
        f"{GITHUB_API_URL}/app/installations/{installation_id}/access_tokens",
        headers=_jwt_headers(jwt_token),
        timeout=20.0,
    )
    if response.status_code != 201:
        raise RuntimeError(
            f"Installation token generation failed: {response.status_code} - {response.text}"
        )
    result: dict[str, Any] = response.json()
    return result


class GitHubAppAuth:
    """Provides cached installation access tokens for a GitHub App."""

    def __init__(self, installation_id: int | None = None) -> None:
        self._default_installation_id = installation_id
        self._token_cache: dict[int, tuple[str, float]] = {}

    def _resolve_installation_id(self, installation_id: int | None) -> int:
        if installation_id is not None:
            return installation_id
        if self._default_installation_id is not None:
            return self._default_installation_id

        settings = get_settings()
        if settings.github_installation_id:
            return int(settings.github_installation_id)

        jwt_token = generate_app_jwt()
        installations = list_app_installations(jwt_token)
        if not installations:
            raise RuntimeError("No GitHub App installations found.")
        return int(installations[0]["id"])

    def get_installation_token(self, installation_id: int | None = None) -> str:
        """Return a valid installation access token, refreshing when near expiry."""
        resolved_id = self._resolve_installation_id(installation_id)
        cached = self._token_cache.get(resolved_id)
        now = time.time()
        if cached and cached[1] - now > 60:
            return cached[0]

        jwt_token = generate_app_jwt()
        token_data = create_installation_token(jwt_token, resolved_id)
        token = token_data.get("token")
        if not token:
            raise RuntimeError("GitHub installation token was not returned.")

        expires_at_raw = token_data.get("expires_at")
        if isinstance(expires_at_raw, str):
            expires_at = datetime.fromisoformat(expires_at_raw.replace("Z", "+00:00")).timestamp()
        else:
            expires_at = now + 3500

        self._token_cache[resolved_id] = (str(token), expires_at)
        return str(token)
