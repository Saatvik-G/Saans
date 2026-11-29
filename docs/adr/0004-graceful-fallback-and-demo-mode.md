# ADR 0004: Multi-Layer Graceful Fallback and Resilient Demo Mode

- **Status**: Accepted
- **Date**: 2026-11-29

## Context
During live evaluations, local development without cloud credentials, or upstream network outages, external APIs (Google Air Quality, Geocoding, Gemini, Firestore) may be unconfigured or unreachable. A life-safety wellness tool must never crash or render a blank screen.

## Decision
1. **Circuit Breaker + Retry with Exponential Backoff & Jitter (`ResilientHttpClient`)**: Outbound HTTP calls enforce a 6s timeout, up to 2 retries with exponential backoff and jitter, and a circuit breaker that opens after 4 consecutive failures.
2. **Curated Diurnal Reference Datasets (`sample_data.py`)**: When keys are absent or upstream calls fail, `AirQualityService` automatically serves realistic 24-hour winter smog profiles for **Delhi** (Severe, AQI 428), **Lucknow** (Very Poor, AQI 336), **Kolkata** (Poor, AQI 254), **Mumbai**, and **Bengaluru**, complete with realistic morning inversion traps (06:00–10:00) and afternoon solar mixing windows (13:00–16:00).
3. **Deterministic Plan & Chat Fallback**: When `GEMINI_API_KEY` is absent or Gemini times out, `GeminiPlannerService` seamlessly serves a localized (English or Hindi) deterministic plan and grounded Q&A answer powered by the Impact Engine.
4. **Transparent UI Signaling + Offline PWA**: Whenever fallback data is active, responses include `demo_mode: true` and the frontend displays a non-intrusive Demo Mode banner. When the browser goes completely offline, the PWA service worker (`sw.js`) and `localStorage` snapshot cache render the last known snapshot and plan with an Offline Mode alert.

## Consequences
- **Positive**: 100% availability out-of-the-box (`make dev` works immediately with zero API keys configured) while seamlessly upgrading to live Google Cloud services when keys are provided.
