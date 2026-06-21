"""Request and response schemas for the OAuth-style authorization endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AuthorizeRequest(BaseModel):
    """Request body for ``POST /authorize``.

    Attributes:
        phoneNumber: The subscriber phone number in E.164 format for which an
            authorization code is requested. Format is validated in the route
            handler (spec FR-002).
    """

    phoneNumber: str = Field(
        ...,
        description="Subscriber phone number in E.164 format.",
        examples=["+12345550100"],
    )

    model_config = {"json_schema_extra": {"example": {"phoneNumber": "+12345550100"}}}


class AuthorizeResponse(BaseModel):
    """Response body for a successful authorization request.

    Attributes:
        authCode: A deterministic authorization code derived from the phone
            number (spec FR-003), to be exchanged at ``POST /token``.
    """

    authCode: str = Field(
        ...,
        description="Deterministic authorization code to exchange at POST /token.",
        examples=["auth-f91c3ae8dd23e7ede0cb893907c03d72"],
    )

    model_config = {
        "json_schema_extra": {
            "example": {"authCode": "auth-f91c3ae8dd23e7ede0cb893907c03d72"},
        }
    }


class TokenResponse(BaseModel):
    """Response body for a successful token exchange at ``POST /token``.

    Attributes:
        access_token: The opaque Bearer token, unique per issuance.
        token_type: The token type; always ``"Bearer"``.
        expires_in: The token lifetime in seconds (for example ``3600``).
    """

    access_token: str = Field(
        ...,
        description="Opaque Bearer token, unique per issuance.",
        examples=["DGpelGVFyzoIx4gaMZNZxSBidLQyaWsZf69J3euRk"],
    )
    token_type: str = Field(
        default="Bearer",
        description="The token type; always 'Bearer'.",
        examples=["Bearer"],
    )
    expires_in: int = Field(
        ...,
        description="Access-token lifetime in seconds.",
        examples=[3600],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "DGpelGVFyzoIx4gaMZNZxSBidLQyaWsZf69J3euRk",
                "token_type": "Bearer",
                "expires_in": 3600,
            }
        }
    }

