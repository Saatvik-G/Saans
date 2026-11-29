# ADR 0002: Coordinate-Grid TTL Caching and Concurrent Request Coalescing

- **Status**: Accepted
- **Date**: 2026-11-29

## Context
During severe winter smog mornings in cities like Delhi, Lucknow, or Kolkata, thousands of users check air quality simultaneously. Upstream calls to the Google Air Quality API and Google Gemini API incur latency and quota cost. Furthermore, nearby users within the same $1\text{ km}^2$ neighborhood experience virtually identical ambient background AQI.

## Decision
1. **1.1 km Grid Keying (`round(lat, 2)`, `round(lon, 2)`)**: All air quality lookups are keyed by coordinates rounded to 2 decimal places ($\approx 1.1\text{ km}$ resolution) with a 15-minute TTL (`CACHE_TTL_SECONDS=900`).
2. **In-Flight Request Coalescing (`AsyncTTLCache.get_or_compute`)**: Concurrent requests for the same cache key share a single in-flight `asyncio.Task`. If 50 requests arrive simultaneously on a cold cache entry, only 1 upstream HTTP call is made.
3. **HTTP Conditional Requests (`ETag` + `Cache-Control`)**: `GET /api/v1/air` computes and returns a deterministic weak `ETag` and `Cache-Control: public, max-age=900`, returning `304 Not Modified` when `If-None-Match` matches.
4. **Plan Caching**: Generated daily plans are cached by `(rounded_lat, rounded_lon, aqi_category, profile_sha256_hash, language)` to avoid redundant Gemini calls for identical profile archetypes.

## Consequences
- **Positive**: Sub-5ms p95 latency on warm cache hits, dramatic reduction in Google API quota consumption, and automatic protection against thundering-herd spikes.
