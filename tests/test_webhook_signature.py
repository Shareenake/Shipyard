"""Tests for GitHub webhook signature verification."""
import hashlib
import hmac

from shipyard.github.webhooks import verify_signature

BODY = b'{"action": "opened"}'
GOOD = "sha256=" + hmac.new(b"secret", BODY, hashlib.sha256).hexdigest()


def test_correct_signature():
    assert verify_signature("secret", BODY, GOOD)


def test_rejects_bad_requests():
    assert not verify_signature("secret", BODY, None)
    assert not verify_signature("secret", BODY, "sha256=wrong")
    assert not verify_signature("other", BODY, GOOD)
    assert not verify_signature("secret", BODY + b" ", GOOD)
    assert not verify_signature("", BODY, GOOD)