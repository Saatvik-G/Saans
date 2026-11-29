"""Centralized domain and HTTP exception hierarchy for Saans.

Maps application errors to consistent JSON HTTP responses in one place.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class SaansError(RuntimeError):
    """Base exception for all application-level errors in Saans."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AuthenticationError(SaansError):
    """Raised when a Firebase ID token or anonymous UID is malformed or unverified."""

    def __init__(self, message: str = "Authentication credentials are invalid.") -> None:
        super().__init__(message=message, status_code=401)


class UpstreamServiceError(SaansError):
    """Raised when an external Google API call fails or trips the circuit breaker."""

    def __init__(self, message: str = "Upstream service is temporarily unavailable.") -> None:
        super().__init__(message=message, status_code=503)


def register_exception_handlers(app: FastAPI) -> None:
    """Register unified exception handlers on the FastAPI instance."""

    @app.exception_handler(SaansError)
    async def handle_saans_error(_request: Request, exc: SaansError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})
