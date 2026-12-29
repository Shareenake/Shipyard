"""Verify GitHub webhook signatures."""

import hashlib
import hmac


def verify_signature(secret: str, body: bytes, header: str | None) -> bool:
    """Return True only if X-Hub-Signature-256 matches the raw request body."""
    if not secret or not header:
        return False
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    expected = f"sha256={digest}"
    # compare_digest avoids leaking information through timing
    return hmac.compare_digest(expected.encode("utf-8"), header.encode("utf-8"))
