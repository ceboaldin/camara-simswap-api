"""Application configuration loaded from environment variables.

All sensitive and environment-specific settings are sourced exclusively from
environment variables (Constitution Principle V: Secure Configuration). Values
are loaded once at import time via ``python-dotenv`` so that a local ``.env``
file is honored during development while real environment variables take
precedence in deployment (for example on Railway).
"""

from __future__ import annotations

import os

from dotenv import load_dotenv

# Load variables from a local .env file if present. Real environment variables
# already set in the process always take precedence over .env values.
load_dotenv()

#: Default access-token lifetime (seconds) when ``TOKEN_TTL_SECONDS`` is unset.
DEFAULT_TOKEN_TTL_SECONDS = 3600


def _read_token_ttl_seconds() -> int:
    """Return the configured access-token lifetime in seconds.

    Reads ``TOKEN_TTL_SECONDS`` from the environment, falling back to
    :data:`DEFAULT_TOKEN_TTL_SECONDS` when the variable is unset, blank, or not
    a valid positive integer.

    Returns:
        The token lifetime in seconds as a positive integer.
    """
    raw_value = os.getenv("TOKEN_TTL_SECONDS", "").strip()
    if not raw_value:
        return DEFAULT_TOKEN_TTL_SECONDS
    try:
        parsed = int(raw_value)
    except ValueError:
        return DEFAULT_TOKEN_TTL_SECONDS
    return parsed if parsed > 0 else DEFAULT_TOKEN_TTL_SECONDS


#: Client identifier accepted by ``POST /token``. Empty when unconfigured.
CLIENT_ID: str = os.getenv("CLIENT_ID", "")

#: Client secret accepted by ``POST /token``. Empty when unconfigured.
CLIENT_SECRET: str = os.getenv("CLIENT_SECRET", "")

#: Access-token lifetime in seconds (real, enforceable expiry).
TOKEN_TTL_SECONDS: int = _read_token_ttl_seconds()

