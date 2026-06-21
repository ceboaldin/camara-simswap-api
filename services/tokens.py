"""In-process access-token registry with real, enforceable expiry.

Tokens issued by ``POST /token`` are opaque, unique-per-issuance strings stored
in a module-level registry alongside their wall-clock expiry. The opaque token
value is the sole documented exception to the determinism rule (spec FR-008 and
FR-019); it must be unique so that genuine 3600-second expiry can be enforced
(spec FR-007, FR-011).

The registry lives in process memory only: there is no persistence and no
external dependency (Constitution Principle VII). It resets on process restart,
which is acceptable for a stateless mock.
"""

from __future__ import annotations

import secrets
import time

import config

#: Maps an opaque access token to its absolute expiry time (epoch seconds).
_TOKEN_REGISTRY: dict[str, float] = {}


def issue_token() -> tuple[str, int]:
    """Issue a new opaque access token with a real expiry.

    Generates a cryptographically random, URL-safe token, registers it with an
    expiry of ``now + TOKEN_TTL_SECONDS``, and returns it together with its
    lifetime in seconds.

    Returns:
        A ``(access_token, expires_in)`` tuple, where ``expires_in`` is the
        token lifetime in seconds (for example ``3600``).
    """
    access_token = secrets.token_urlsafe(32)
    expires_in = config.TOKEN_TTL_SECONDS
    _TOKEN_REGISTRY[access_token] = time.time() + expires_in
    return access_token, expires_in


def is_token_valid(access_token: str) -> bool:
    """Return whether an access token is known and not expired.

    Unknown or forged tokens return ``False``. Expired tokens are removed from
    the registry and also return ``False`` (spec FR-011).

    Args:
        access_token: The bearer token presented by the client.

    Returns:
        ``True`` only if the token was issued by this service and its lifetime
        has not yet elapsed.
    """
    expires_at = _TOKEN_REGISTRY.get(access_token)
    if expires_at is None:
        return False
    if time.time() >= expires_at:
        # Proactively evict expired tokens so the registry stays small.
        _TOKEN_REGISTRY.pop(access_token, None)
        return False
    return True

