# Authenticate as a GitHub App and obtain installation tokens


"""GitHub App authentication utilities."""

import time
from pathlib import Path

import jwt

from shipyard.settings import get_settings


PROJECT_ROOT = Path(__file__).resolve().parents[3]


def generate_app_jwt() -> str:
    """Generate a short-lived JWT for authenticating as the GitHub App."""

    settings = get_settings()

    if not settings.github_client_id:
        raise ValueError("GITHUB_CLIENT_ID is not configured.")

    private_key_path = Path(settings.github_private_key_path)

    if not private_key_path.is_absolute():
        private_key_path = PROJECT_ROOT / private_key_path

    if not private_key_path.exists():
        raise FileNotFoundError(
            f"GitHub private key not found: {private_key_path}"
        )

    private_key = private_key_path.read_bytes()

    now = int(time.time())

    payload = {
        "iat": now - 60,
        "exp": now + 540,
        "iss": settings.github_client_id,
    }

    return jwt.encode(
        payload,
        private_key,
        algorithm="RS256",
    )
