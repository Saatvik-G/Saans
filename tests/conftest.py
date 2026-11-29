"""Shared pytest fixtures for Saans backend tests."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from backend.app.dependencies import (
    get_air_cache,
    get_plan_cache,
    get_profile_repo,
    get_rate_limiter,
)
from backend.app.main import app


@pytest.fixture(autouse=True)
def reset_state() -> Iterator[None]:
    """Clear caches, rate limiters, and in-memory profile store before each test."""
    get_air_cache().clear()
    get_plan_cache().clear()
    get_rate_limiter().reset()
    get_profile_repo()._memory_store.clear()
    yield


@pytest.fixture()
def client() -> Iterator[TestClient]:
    """Return a FastAPI TestClient instance."""
    with TestClient(app) as test_client:
        yield test_client
