"""CAMARA-compliant error model and centralized exception handling.

Every error response across all endpoints uses the CAMARA standard error body
``{ "status": <int>, "code": "<UPPER_SNAKE>", "message": "<text>" }`` (Constitution
Principle III; spec FR-018). Handlers registered here translate domain errors,
``HTTPException``, request-validation errors, and uncaught exceptions into that
shape without leaking stack traces or internal details (spec FR-021).
"""

from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorResponse(BaseModel):
    """CAMARA standard error body returned by every failing endpoint.

    Attributes:
        status: The HTTP status code, mirrored in the body for convenience.
        code: A CAMARA error code in UPPER_SNAKE_CASE (for example ``NOT_FOUND``).
        message: A human-readable, non-sensitive description of the error.
    """

    status: int
    code: str
    message: str


class CamaraError(Exception):
    """Domain exception carrying a CAMARA-compliant error payload.

    Raising this from route handlers or services guarantees a uniformly shaped
    error response via the registered exception handler.

    Args:
        status_code: The HTTP status code to return.
        code: The CAMARA error code (UPPER_SNAKE_CASE).
        message: A human-readable, non-sensitive error description.
    """

    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


#: Maps HTTP status codes to their conventional CAMARA error codes.
_STATUS_TO_CODE = {
    status.HTTP_400_BAD_REQUEST: "INVALID_ARGUMENT",
    status.HTTP_401_UNAUTHORIZED: "UNAUTHENTICATED",
    status.HTTP_403_FORBIDDEN: "PERMISSION_DENIED",
    status.HTTP_404_NOT_FOUND: "NOT_FOUND",
    status.HTTP_422_UNPROCESSABLE_ENTITY: "INVALID_ARGUMENT",
}


def _error_json(status_code: int, code: str, message: str) -> JSONResponse:
    """Build a ``JSONResponse`` carrying a CAMARA error body.

    Args:
        status_code: The HTTP status code for the response.
        code: The CAMARA error code (UPPER_SNAKE_CASE).
        message: A human-readable, non-sensitive error description.

    Returns:
        A ``JSONResponse`` whose body matches :class:`ErrorResponse`.
    """
    body = ErrorResponse(status=status_code, code=code, message=message)
    return JSONResponse(status_code=status_code, content=body.model_dump())


def register_exception_handlers(app: FastAPI) -> None:
    """Register all CAMARA error handlers on the FastAPI application.

    Installs handlers for :class:`CamaraError`, ``HTTPException``,
    ``RequestValidationError`` (HTTP 422), and a catch-all for unexpected
    exceptions (HTTP 500) so that no response ever leaks a stack trace.

    Args:
        app: The FastAPI application to attach the handlers to.
    """

    @app.exception_handler(CamaraError)
    async def _handle_camara_error(_request: Request, exc: CamaraError) -> JSONResponse:
        """Render a :class:`CamaraError` as a CAMARA error body."""
        return _error_json(exc.status_code, exc.code, exc.message)

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_exception(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        """Render an ``HTTPException`` using the matching CAMARA code."""
        code = _STATUS_TO_CODE.get(exc.status_code, "ERROR")
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return _error_json(exc.status_code, code, message)

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        _request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        """Render request-validation failures as CAMARA ``INVALID_ARGUMENT``."""
        return _error_json(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "INVALID_ARGUMENT",
            "The request payload failed validation.",
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(_request: Request, _exc: Exception) -> JSONResponse:
        """Render any uncaught exception as a generic CAMARA ``INTERNAL`` error."""
        return _error_json(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INTERNAL",
            "An unexpected internal error occurred.",
        )

