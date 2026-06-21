"""SIM Swap check endpoint (``POST /sim-swap/v2/check``).

This Bearer-protected endpoint returns a deterministic SIM swap decision derived
solely from the seeded dataset (spec FR-009 through FR-016). It is mounted under
the CAMARA-style versioned base path ``/sim-swap/v2``.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from errors import CamaraError
from models.simswap import CheckRequest, CheckResponse
from services import seed_data, tokens

router = APIRouter(prefix="/sim-swap/v2", tags=["sim-swap"])

#: Bearer security scheme. ``auto_error=False`` lets us return CAMARA-compliant
#: error bodies instead of FastAPI's default 403 response, while still surfacing
#: the "Authorize" button in the Swagger UI so a token can be supplied there.
_bearer_scheme = HTTPBearer(auto_error=False)


def require_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> str:
    """Validate the ``Authorization: Bearer <token>`` credentials.

    Rejects missing or malformed credentials, and any token that was not issued
    by this service or whose lifetime has elapsed, with ``401 UNAUTHENTICATED``
    (spec FR-010, FR-011).

    Args:
        credentials: The parsed Bearer credentials extracted by the security
            scheme, or ``None`` when the header is absent or not a Bearer scheme.

    Returns:
        The validated opaque access token.

    Raises:
        CamaraError: With status ``401`` when the header is missing/malformed or
            the token is unknown or expired.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise CamaraError(
            status.HTTP_401_UNAUTHORIZED,
            "UNAUTHENTICATED",
            "A valid Bearer access token is required.",
        )

    token = credentials.credentials.strip()
    if not tokens.is_token_valid(token):
        raise CamaraError(
            status.HTTP_401_UNAUTHORIZED,
            "UNAUTHENTICATED",
            "The access token is invalid or has expired.",
        )
    return token


@router.post("/check", response_model=CheckResponse)
def check_sim_swap(
    payload: CheckRequest,
    _token: str = Depends(require_bearer_token),
) -> CheckResponse:
    """Return whether a SIM swap occurred for the given number and window.

    Requires a valid Bearer token. The phone number must be present in the
    seeded dataset; unknown numbers yield ``404 NOT_FOUND`` (spec FR-016). The
    ``swapped`` decision follows the deterministic seeded rules (spec FR-012
    through FR-015).

    Args:
        payload: The validated request body containing ``phoneNumber`` and an
            optional ``maxAge``.
        _token: The validated access token, injected by the Bearer dependency.

    Returns:
        A :class:`CheckResponse` carrying the ``swapped`` boolean.

    Raises:
        CamaraError: ``400`` if the phone number is malformed; ``404`` if it is
            not in the seeded dataset.
    """
    if not seed_data.is_valid_e164(payload.phoneNumber):
        raise CamaraError(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_ARGUMENT",
            "phoneNumber must be a valid E.164 number.",
        )

    if not seed_data.is_seeded_subscriber(payload.phoneNumber):
        raise CamaraError(
            status.HTTP_404_NOT_FOUND,
            "NOT_FOUND",
            "The requested phone number was not found.",
        )

    swapped = seed_data.evaluate_sim_swap(payload.phoneNumber, payload.maxAge)
    return CheckResponse(swapped=swapped)



