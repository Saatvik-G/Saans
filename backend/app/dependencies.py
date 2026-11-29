"""FastAPI dependency injection providers for shared services and caches."""

from __future__ import annotations

from functools import lru_cache

from backend.app.config import Settings, get_settings
from backend.app.middleware import TokenBucketRateLimiter
from backend.app.models.api import PersonalizedPlanResponse
from backend.app.models.domain import AirQualitySnapshot
from backend.app.services.air_service import AirQualityService
from backend.app.services.cache import AsyncTTLCache
from backend.app.services.gemini_service import GeminiPlannerService
from backend.app.services.http_client import ResilientHttpClient
from backend.app.services.profile_repo import ProfileRepository


@lru_cache(maxsize=1)
def get_http_client() -> ResilientHttpClient:
    """Return shared async HTTP client singleton."""
    return ResilientHttpClient()


@lru_cache(maxsize=1)
def get_air_cache() -> AsyncTTLCache[AirQualitySnapshot]:
    """Return 15-minute TTL cache for air quality snapshots."""
    settings = get_settings()
    return AsyncTTLCache[AirQualitySnapshot](ttl_seconds=float(settings.cache_ttl_seconds))


@lru_cache(maxsize=1)
def get_plan_cache() -> AsyncTTLCache[PersonalizedPlanResponse]:
    """Return 15-minute TTL cache for personalized daily plans."""
    settings = get_settings()
    return AsyncTTLCache[PersonalizedPlanResponse](ttl_seconds=float(settings.cache_ttl_seconds))


@lru_cache(maxsize=1)
def get_rate_limiter() -> TokenBucketRateLimiter:
    """Return shared token-bucket rate limiter."""
    settings = get_settings()
    return TokenBucketRateLimiter(rate_per_minute=settings.rate_limit_per_minute)


@lru_cache(maxsize=1)
def get_air_service() -> AirQualityService:
    """Return AirQualityService wired with settings, HTTP client, and cache."""
    return AirQualityService(
        settings=get_settings(),
        http_client=get_http_client(),
        cache=get_air_cache(),
    )


@lru_cache(maxsize=1)
def get_gemini_service() -> GeminiPlannerService:
    """Return GeminiPlannerService wired with settings and plan cache."""
    return GeminiPlannerService(
        settings=get_settings(),
        plan_cache=get_plan_cache(),
    )


@lru_cache(maxsize=1)
def get_profile_repo() -> ProfileRepository:
    """Return ProfileRepository wired with settings."""
    return ProfileRepository(settings=get_settings())


def get_app_settings() -> Settings:
    """FastAPI dependency returning Settings."""
    return get_settings()
