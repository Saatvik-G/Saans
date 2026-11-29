"""Security headers, request ID correlation, payload size limit, and token-bucket rate limiter."""

from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse

from backend.app.logging_config import request_id_ctx

logger = logging.getLogger(__name__)


class TokenBucketRateLimiter:
    """In-memory token-bucket rate limiter keyed by client IP and anonymous UID."""

    def __init__(self, rate_per_minute: int = 60) -> None:
        self._capacity = float(max(1, rate_per_minute))
        self._refill_rate = self._capacity / 60.0  # tokens per second
        self._buckets: dict[str, tuple[float, float]] = defaultdict(
            lambda: (self._capacity, time.monotonic())
        )

    def allow(self, key: str) -> bool:
        """Consume 1 token for key; return False if bucket is exhausted."""
        now = time.monotonic()
        tokens, last_time = self._buckets[key]
        elapsed = max(0.0, now - last_time)
        tokens = min(self._capacity, tokens + elapsed * self._refill_rate)
        if tokens < 1.0:
            self._buckets[key] = (tokens, now)
            return False
        self._buckets[key] = (tokens - 1.0, now)
        return True

    def reset(self) -> None:
        """Clear all rate limit buckets (used in tests)."""
        self._buckets.clear()


class SecurityAndObservabilityMiddleware(BaseHTTPMiddleware):
    """Applies strict security headers, request size enforcement, rate limiting, and request IDs."""

    def __init__(
        self,
        app: object,
        rate_limiter: TokenBucketRateLimiter,
        max_request_bytes: int = 32768,
    ) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self._rate_limiter = rate_limiter
        self._max_request_bytes = max_request_bytes

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token_ctx = request_id_ctx.set(req_id)

        try:
            # 1. Enforce request body size limit via Content-Length header or stream check
            content_length = request.headers.get("content-length")
            if content_length and int(content_length) > self._max_request_bytes:
                return self._attach_headers(
                    JSONResponse(
                        status_code=413,
                        content={"detail": "Request payload exceeds maximum allowed size (32 KB)."},
                    ),
                    req_id,
                )

            # 2. Enforce per-IP and per-UID rate limiting on API routes
            if request.url.path.startswith("/api/"):
                client_ip = request.client.host if request.client else "unknown"
                uid = request.headers.get("X-Anonymous-UID", "anon")[:64]
                bucket_key = f"{client_ip}:{uid}"
                if not self._rate_limiter.allow(bucket_key):
                    return self._attach_headers(
                        JSONResponse(
                            status_code=429,
                            content={
                                "detail": "Rate limit exceeded. Please slow down and try again shortly."
                            },
                        ),
                        req_id,
                    )

            response = await call_next(request)
            return self._attach_headers(response, req_id)
        finally:
            request_id_ctx.reset(token_ctx)

    @staticmethod
    def _attach_headers(response: Response, req_id: str) -> Response:
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(self), microphone=(), camera=()"
        response.headers["Strict-Transport-Security"] = (
            "max-age=63072000; includeSubDomains; preload"
        )
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        return response
