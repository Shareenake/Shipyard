"""GitHub integration package.

Only read-side helpers and signature verification are re-exported here.
`GitHubWriteClient` must be imported directly from `shipyard.github.write_client`
and only inside `shipyard.actions.executor`.
"""

from shipyard.github.auth import GitHubAppAuth, generate_app_jwt
from shipyard.github.read_client import GitHubReadClient
from shipyard.github.webhooks import verify_signature

__all__ = [
    "GitHubAppAuth",
    "GitHubReadClient",
    "generate_app_jwt",
    "verify_signature",
]
