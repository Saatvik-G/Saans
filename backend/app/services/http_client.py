"""Shared async HTTP client with exponential backoff, jitter, timeouts, and circuit breaker."""

from __future__ import annotations

import asyncio
import logging
import random
import time

import httpx

from backend.app.errors import UpstreamServiceError

logger = logging.getLogger(__name__)


class CircuitBreakerOpenError(UpstreamServiceError):
    """Raised when the circuit breaker is open due to consecutive upstream failures."""


class ResilientHttpClient:
    """Shared httpx.AsyncClient wrapper with circuit breaker and retry logic."""

    def __init__(
        self,
        timeout_seconds: float = 6.0,
        max_retries: int = 2,
        failure_threshold: int = 4,
        recovery_timeout_seconds: float = 30.0,
    ) -> None:
        self._timeout = httpx.Timeout(timeout_seconds, connect=3.0)
        self._max_retries = max_retries
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout_seconds
        self._consecutive_failures = 0
        self._opened_at: float | None = None
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self._timeout,
                limits=httpx.Limits(max_keepalive_connections=20, max_connections=50),
                follow_redirects=False,
            )
        return self._client

    def _check_circuit(self) -> None:
        if self._opened_at is not None:
            elapsed = time.monotonic() - self._opened_at
            if elapsed < self._recovery_timeout:
                raise CircuitBreakerOpenError("Circuit breaker is open for upstream service")
            self._opened_at = None
            self._consecutive_failures = 0

    def _record_success(self) -> None:
        self._consecutive_failures = 0
        self._opened_at = None

    def _record_failure(self) -> None:
        self._consecutive_failures += 1
        if self._consecutive_failures >= self._failure_threshold:
            self._opened_at = time.monotonic()
            logger.warning("Circuit breaker tripped after %d failures", self._consecutive_failures)

    @staticmethod
    async def _sleep_with_jitter(attempt: int) -> None:
        jitter = (attempt + 1) * 0.05 + (random.randint(10, 80) / 1000.0)  # noqa: S311
        await asyncio.sleep((0.2 * (2**attempt)) + jitter)

    async def request_json(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str] | None = None,
        json_body: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, object]:
        """Perform an HTTP request with retry + exponential backoff + jitter."""
        self._check_circuit()
        client = await self._get_client()
        last_exc: Exception | None = None

        for attempt in range(self._max_retries + 1):
            try:
                response = await client.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json_body,
                    headers=headers,
                )
                response.raise_for_status()
                self._record_success()
                payload: dict[str, object] = response.json()
                return payload
            except Exception as exc:
                last_exc = exc
                if attempt < self._max_retries:
                    await self._sleep_with_jitter(attempt)

        self._record_failure()
        raise UpstreamServiceError(
            f"HTTP request failed after retries: {type(last_exc).__name__}"
        ) from last_exc

    async def close(self) -> None:
        """Close underlying connection pool."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
