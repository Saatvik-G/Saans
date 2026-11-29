"""Async in-memory TTL cache with request coalescing (singleflight) and ETag computation."""

from __future__ import annotations

import asyncio
import hashlib
import time
from collections.abc import Callable, Coroutine
from typing import Any


class AsyncTTLCache[T]:
    """Thread/coroutine-safe in-memory TTL cache with concurrent request coalescing."""

    def __init__(self, ttl_seconds: float = 900.0, max_entries: int = 512) -> None:
        self._ttl_seconds = ttl_seconds
        self._max_entries = max_entries
        self._store: dict[str, tuple[float, T, str]] = {}
        self._inflight: dict[str, asyncio.Task[T]] = {}
        self._lock = asyncio.Lock()

    @staticmethod
    def compute_etag(key: str, timestamp: float) -> str:
        """Generate a weak ETag for HTTP conditional caching."""
        digest = hashlib.sha256(f"{key}:{int(timestamp)}".encode()).hexdigest()[:16]
        return f'W/"{digest}"'

    async def get(self, key: str) -> tuple[T, str] | None:
        """Retrieve a value and its ETag if present and unexpired."""
        now = time.monotonic()
        entry = self._store.get(key)
        if entry is not None:
            expires_at, val, etag = entry
            if now < expires_at:
                return val, etag
            self._store.pop(key, None)
        return None

    async def set(self, key: str, value: T) -> str:
        """Insert a value into the cache and return its ETag."""
        now = time.monotonic()
        if len(self._store) >= self._max_entries:
            # Evict earliest expiring entry
            oldest_key = min(self._store, key=lambda k: self._store[k][0])
            self._store.pop(oldest_key, None)
        etag = self.compute_etag(key, now)
        self._store[key] = (now + self._ttl_seconds, value, etag)
        return etag

    async def get_or_compute(
        self,
        key: str,
        factory: Callable[[], Coroutine[Any, Any, T]],
    ) -> tuple[T, str]:
        """Return cached value or coalesce concurrent identical calls into one factory invocation."""
        cached = await self.get(key)
        if cached is not None:
            return cached

        async with self._lock:
            cached = await self.get(key)
            if cached is not None:
                return cached
            task = self._inflight.get(key)
            if task is None:
                task = asyncio.create_task(factory())
                self._inflight[key] = task

        try:
            result = await task
        finally:
            async with self._lock:
                self._inflight.pop(key, None)

        async with self._lock:
            existing = await self.get(key)
            if existing is not None:
                return existing
            etag = await self.set(key, result)
            return result, etag

    def clear(self) -> None:
        """Clear all entries (used in tests)."""
        self._store.clear()
        self._inflight.clear()
