"""Shared async HTTP client with exponential backoff, jitter, timeouts, and circuit breaker."""

from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class CircuitBreakerOpenError(RuntimeError):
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
            # Half-open probe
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

    async def request_json(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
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
                if response.status_code >= 500 or response.status_code == 429:
                    response.raise_for_status()
                response.raise_for_status()
                self._record_success()
                data: dict[str, Any] = response.json()
                return data
            except Exception as exc:
                last_exc = exc
                if attempt < self._max_retries:
                    # Deterministic-bounded jitter for security compliance (non-cryptographic backoff)
                    jitter = (attempt + 1) * 0.05 + (random.randint(10, 80) / 1000.0)  # noqa: S311
                    backoff = (0.2 * (2**attempt)) + jitter
                    await asyncio.sleep(backoff)

        self._record_failure()
        raise RuntimeError(
            f"HTTP request failed after retries: {type(last_exc).__name__}"
        ) from last_exc

    async def close(self) -> None:
        """Close underlying connection pool."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
