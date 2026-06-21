"""Request and response schemas for the SIM Swap check endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field, StrictInt


class CheckRequest(BaseModel):
    """Request body for ``POST /sim-swap/v2/check``.

    Attributes:
        phoneNumber: The subscriber phone number in E.164 format (for example
            ``+12345550100``). Format is validated in the route handler against
            the seeded dataset rules.
        maxAge: Optional recency window in hours. Must be an integer ``>= 0``;
            fractional or non-numeric values are rejected with a validation
            error (spec FR-017). When omitted, the window is treated as
            unbounded (spec Assumptions).
    """

    phoneNumber: str = Field(
        ...,
        description=(
            "Subscriber phone number in E.164 format. Seeded numbers: "
            "`+12345550100` (swapped 2h ago → true when maxAge >= 2), "
            "`+12345550101` (swapped 50h ago → true when maxAge >= 50), "
            "`+12345550102` (never swapped → always false). Any other number "
            "returns 404 NOT_FOUND."
        ),
        examples=["+12345550100"],
    )
    maxAge: StrictInt | None = Field(
        default=None,
        ge=0,
        description="Recency window in hours (integer >= 0). Omit for an unbounded window.",
        examples=[2],
    )

    model_config = {
        "json_schema_extra": {
            "example": {"phoneNumber": "+12345550100", "maxAge": 2},
        }
    }


class CheckResponse(BaseModel):
    """Response body for a successful SIM Swap check.

    Attributes:
        swapped: ``True`` if a SIM swap occurred within the requested window,
            otherwise ``False``.
    """

    swapped: bool = Field(
        ...,
        description="True if a SIM swap occurred within the requested window.",
        examples=[True],
    )

    model_config = {"json_schema_extra": {"example": {"swapped": True}}}

