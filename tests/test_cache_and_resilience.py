"""Tests for AsyncTTLCache request coalescing, ResilientHttpClient circuit breaker, and respx Google API mocks."""

from __future__ import annotations

import asyncio

import httpx
import pytest
import respx

from backend.app.config import Settings
from backend.app.models.domain import AirQualitySnapshot
from backend.app.services.air_service import (
    GOOGLE_AQ_CURRENT_URL,
    GOOGLE_GEOCODE_URL,
    AirQualityService,
)
from backend.app.services.cache import AsyncTTLCache
from backend.app.services.http_client import CircuitBreakerOpenError, ResilientHttpClient


@pytest.mark.asyncio
async def test_async_ttl_cache_coalesces_concurrent_lookups() -> None:
    cache = AsyncTTLCache[int](ttl_seconds=60.0, max_entries=3)
    call_count = 0

    async def slow_factory() -> int:
        nonlocal call_count
        call_count += 1
        await asyncio.sleep(0.05)
        return 42

    # Launch 15 concurrent requests for the same key -> factory must run only ONCE
    results = await asyncio.gather(
        *[cache.get_or_compute("same-key", slow_factory) for _ in range(15)]
    )
    assert call_count == 1
    for val, etag in results:
        assert val == 42
        assert etag.startswith('W/"')

    # Test max_entries eviction
    await cache.set("k1", 1)
    await cache.set("k2", 2)
    await cache.set("k3", 3)
    await cache.set("k4", 4)
    assert len(cache._store) <= 3


@pytest.mark.asyncio
@respx.mock
async def test_resilient_http_client_retries_and_trips_circuit_breaker() -> None:
    url = "https://example.com/api/test"
    respx.get(url).mock(return_value=httpx.Response(503))

    client = ResilientHttpClient(
        timeout_seconds=1.0,
        max_retries=1,
        failure_threshold=2,
        recovery_timeout_seconds=60.0,
    )

    with pytest.raises(RuntimeError):
        await client.request_json("GET", url)
    with pytest.raises(RuntimeError):
        await client.request_json("GET", url)

    # Third call must immediately raise CircuitBreakerOpenError without hitting network
    with pytest.raises(CircuitBreakerOpenError):
        await client.request_json("GET", url)

    await client.close()


@pytest.mark.asyncio
@respx.mock
async def test_air_service_live_google_air_quality_and_geocoding_mock() -> None:
    respx.post(GOOGLE_AQ_CURRENT_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "indexes": [
                    {
                        "code": "ind_cpcb",
                        "aqi": 380,
                        "dominantPollutant": "pm25",
                    }
                ],
                "pollutants": [
                    {"code": "pm25", "concentration": {"value": 225.4}},
                    {"code": "pm10", "concentration": {"value": 360.8}},
                ],
                "healthRecommendations": {
                    "generalPopulation": "Limit prolonged outdoor exertion during morning smog."
                },
            },
        )
    )
    respx.get(GOOGLE_GEOCODE_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {
                        "formatted_address": "Connaught Place, New Delhi, Delhi, India",
                        "geometry": {"location": {"lat": 28.6315, "lng": 77.2167}},
                    }
                ]
            },
        )
    )

    settings = Settings(
        google_air_quality_api_key="live-aq-key",
        google_maps_api_key="live-maps-key",
    )
    http_client = ResilientHttpClient(max_retries=0)
    cache = AsyncTTLCache[AirQualitySnapshot](ttl_seconds=60.0)
    service = AirQualityService(settings=settings, http_client=http_client, cache=cache)

    loc_resp = await service.search_locations("Connaught Place")
    assert loc_resp.demo_mode is False
    assert loc_resp.results[0].lat == 28.63
    assert loc_resp.results[0].lon == 77.22

    snap, _etag = await service.get_air_snapshot(28.6315, 77.2167, "New Delhi")
    assert snap.demo_mode is False
    assert snap.aqi == 380
    assert snap.pm25_ugm3 == 225.4
    assert snap.pm10_ugm3 == 360.8
    assert snap.location.lat == 28.63

    await http_client.close()


@pytest.mark.asyncio
@respx.mock
async def test_air_service_429_and_500_upstream_failure_falls_back_to_demo_mode() -> None:
    """Explicit failure path: Google Air Quality API & Geocoding API return 429/500 -> graceful demo fallback."""
    respx.post(GOOGLE_AQ_CURRENT_URL).mock(return_value=httpx.Response(429))
    respx.get(GOOGLE_GEOCODE_URL).mock(return_value=httpx.Response(500))

    settings = Settings(
        google_air_quality_api_key="live-aq-key",
        google_maps_api_key="live-maps-key",
    )
    http_client = ResilientHttpClient(max_retries=0)
    cache = AsyncTTLCache[AirQualitySnapshot](ttl_seconds=60.0)
    service = AirQualityService(settings=settings, http_client=http_client, cache=cache)

    loc_resp = await service.search_locations("Lucknow")
    assert loc_resp.demo_mode is True
    assert loc_resp.results[0].name == "Lucknow"

    snap, _etag = await service.get_air_snapshot(26.85, 80.95, "Lucknow")
    assert snap.demo_mode is True
    assert snap.aqi == 336
    assert snap.location.city == "Lucknow"

    await http_client.close()
