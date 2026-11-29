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


class PayloadTooLargeError(SaansError):
    """Raised when a request payload exceeds the configured byte limit (HTTP 413)."""

    def __init__(
        self, message: str = "Request payload exceeds maximum allowed size (32 KB)."
    ) -> None:
        super().__init__(message=message, status_code=413)


class RateLimitExceededError(SaansError):
    """Raised when a client exceeds its token-bucket request quota (HTTP 429)."""

    def __init__(
        self,
        message: str = "Rate limit exceeded. Please slow down and try again shortly.",
    ) -> None:
        super().__init__(message=message, status_code=429)


class UpstreamServiceError(SaansError):
    """Raised when an external Google API call fails or trips the circuit breaker."""

    def __init__(self, message: str = "Upstream service is temporarily unavailable.") -> None:
        super().__init__(message=message, status_code=503)


def to_error_response(exc: SaansError) -> JSONResponse:
    """Convert any SaansError into a standard JSONResponse."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


def register_exception_handlers(app: FastAPI) -> None:
    """Register unified exception handlers on the FastAPI instance."""

    @app.exception_handler(SaansError)
    async def handle_saans_error(_request: Request, exc: SaansError) -> JSONResponse:
        return to_error_response(exc)
