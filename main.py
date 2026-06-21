"""Application entry point for the CAMARA SIM Swap mock API.

Creates the FastAPI application, registers CAMARA-compliant exception handlers,
and mounts the authorization and SIM Swap routers. The ASGI callable exposed
here, ``app``, is the target referenced by the ``Procfile`` and by
``uvicorn main:app``.

This service is a self-contained mock for demonstration only: it performs no
external network calls and serves deterministic responses from seeded data
(Constitution Principles VII and VIII).
"""

from __future__ import annotations

from fastapi import FastAPI

from errors import register_exception_handlers
from routers import auth, simswap

app = FastAPI(
    title="CAMARA SIM Swap Mock API",
    description=(
        "Mock implementation of the CAMARA SIM Swap flow for **testing and "
        "presentation purposes**. All responses derive from in-repository "
        "seeded data and are deterministic; no real telecom systems or external "
        "services are contacted.\n\n"
        "## Authentication flow\n\n"
        "1. **POST `/authorize`** with a phone number → receive an `authCode`.\n"
        "2. **POST `/token`** with the `authCode` and client credentials → "
        "receive a Bearer `access_token` (`expires_in = 3600`).\n"
        "3. Click the **Authorize** button (top right) and paste the "
        "`access_token` (without the word `Bearer`).\n"
        "4. **POST `/sim-swap/v2/check`** with a phone number → receive the "
        "`swapped` decision.\n\n"
        "## Seeded test data (`/sim-swap/v2/check`)\n\n"
        "| phoneNumber | Last SIM swap | Result |\n"
        "|-------------|---------------|--------|\n"
        "| `+12345550100` | 2 hours ago | `swapped: true` when `maxAge >= 2` |\n"
        "| `+12345550101` | 50 hours ago | `swapped: true` when `maxAge >= 50` |\n"
        "| `+12345550102` | never | always `swapped: false` |\n"
        "| any other number | — | `404 NOT_FOUND` |\n\n"
        "## Environment variables\n\n"
        "| Variable | Required | Default | Description |\n"
        "|----------|----------|---------|-------------|\n"
        "| `CLIENT_ID` | **Required** | _none_ | Client identifier accepted by "
        "`POST /token`. |\n"
        "| `CLIENT_SECRET` | **Required** | _none_ | Client secret accepted by "
        "`POST /token`. |\n"
        "| `TOKEN_TTL_SECONDS` | Optional | `3600` | Access-token lifetime in "
        "seconds. |\n"
    ),
    version="2.0.0",
)

register_exception_handlers(app)
app.include_router(auth.router)
app.include_router(simswap.router)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    """Return a simple liveness payload for health checks.

    Returns:
        A small JSON object indicating the service is running.
    """
    return {"status": "ok"}

