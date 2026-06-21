"""OAuth-style authorization endpoints (``POST /authorize`` and ``POST /token``).

These endpoints model the CAMARA authorization-code flow:

* ``POST /authorize`` returns a deterministic authorization code for a phone
  number (spec FR-001 through FR-003).
* ``POST /token`` exchanges that code plus client credentials (form-encoded) for
  an opaque Bearer access token with a real 3600-second expiry (spec FR-004
  through FR-008).

Both endpoints are mounted at the application root.
"""

from __future__ import annotations

from fastapi import APIRouter, Form, status

import config
from errors import CamaraError
from models.auth import AuthorizeRequest, AuthorizeResponse, TokenResponse
from services import seed_data, tokens

router = APIRouter(tags=["auth"])


@router.post("/authorize", response_model=AuthorizeResponse)
def authorize(payload: AuthorizeRequest) -> AuthorizeResponse:
    """Issue a deterministic authorization code for a phone number.

    Args:
        payload: The validated request body containing ``phoneNumber``.

    Returns:
        An :class:`AuthorizeResponse` carrying the deterministic ``authCode``.

    Raises:
        CamaraError: ``400`` if the phone number is not valid E.164.
    """
    if not seed_data.is_valid_e164(payload.phoneNumber):
        raise CamaraError(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_ARGUMENT",
            "phoneNumber must be a valid E.164 number.",
        )

    auth_code = seed_data.derive_auth_code(payload.phoneNumber)
    return AuthorizeResponse(authCode=auth_code)


@router.post("/token", response_model=TokenResponse)
def token(
    grant_type: str = Form(
        ...,
        description="OAuth2 grant type. Must be 'authorization_code'.",
        examples=["authorization_code"],
    ),
    code: str = Form(
        ...,
        description="The authorization code obtained from POST /authorize.",
        examples=["auth-f91c3ae8dd23e7ede0cb893907c03d72"],
    ),
    client_id: str = Form(
        ...,
        description="Client identifier (see the CLIENT_ID environment variable).",
        examples=["demo-client"],
    ),
    client_secret: str = Form(
        ...,
        description="Client secret (see the CLIENT_SECRET environment variable).",
        examples=["demo-secret"],
    ),
) -> TokenResponse:
    """Exchange an authorization code and client credentials for an access token.

    Accepts an ``application/x-www-form-urlencoded`` body per the OAuth2
    authorization-code convention (spec FR-004). Validates the grant type and
    code (``400``), and the client credentials against configuration (``401``),
    before issuing an opaque Bearer token with a real 3600-second expiry.

    Args:
        grant_type: Must be ``authorization_code``.
        code: The authorization code obtained from ``/authorize``.
        client_id: The client identifier to validate against configuration.
        client_secret: The client secret to validate against configuration.

    Returns:
        A :class:`TokenResponse` with the access token, ``Bearer`` type, and
        ``expires_in`` lifetime in seconds.

    Raises:
        CamaraError: ``400`` for an unsupported grant type or empty code;
            ``401`` for missing or invalid client credentials.
    """
    if grant_type != "authorization_code":
        raise CamaraError(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_ARGUMENT",
            "grant_type must be 'authorization_code'.",
        )

    if not code.strip():
        raise CamaraError(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_ARGUMENT",
            "An authorization code is required.",
        )

    if not _credentials_valid(client_id, client_secret):
        raise CamaraError(
            status.HTTP_401_UNAUTHORIZED,
            "UNAUTHENTICATED",
            "Invalid client credentials.",
        )

    access_token, expires_in = tokens.issue_token()
    return TokenResponse(access_token=access_token, expires_in=expires_in)


def _credentials_valid(client_id: str, client_secret: str) -> bool:
    """Return whether the supplied client credentials match configuration.

    Args:
        client_id: The client identifier supplied in the token request.
        client_secret: The client secret supplied in the token request.

    Returns:
        ``True`` only if both values match the configured credentials and the
        server is configured with non-empty credentials.
    """
    if not config.CLIENT_ID or not config.CLIENT_SECRET:
        return False
    return client_id == config.CLIENT_ID and client_secret == config.CLIENT_SECRET

