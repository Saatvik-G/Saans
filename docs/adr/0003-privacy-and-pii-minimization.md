# ADR 0003: Privacy-by-Design, PII Minimization, and Coarse Household Categories

- **Status**: Accepted
- **Date**: 2026-11-29

## Context
Personalizing air quality advice requires knowing where the user is and whether their household has vulnerable members (young children, elderly, or respiratory/heart sensitivity). Storing exact home GPS coordinates or specific medical diagnoses creates unnecessary privacy and regulatory risk.

## Decision
1. **Strict 2-Decimal Coordinate Rounding at Ingestion**: Pydantic validators on `CoarseLocation` and client-side `roundCoordinate()` truncate latitude and longitude to 2 decimal places ($\approx 1.1\text{ km}$) before any logging, caching, or API transmission. Browser geolocation is triggered only on explicit user click with a visible explanation.
2. **Coarse Household Attributes Only**: Health vulnerability is represented as a single coarse boolean flag (`has_sensitive_member: bool`), never stored by diagnosis name. Structured JSON logging (`logging_config.py`) explicitly scrubs sensitive keys and never logs request bodies.
3. **Anonymous UID + 30-Day TTL + User-Initiated Erasure**: Firestore documents (`saans_profiles/{uid}`) are keyed by verified Firebase Anonymous Auth UIDs, stamped with a 30-day TTL (`expires_at_iso` and `ttl_timestamp`), protected by owner-only `firestore.rules` that reject PII keys (`name`, `email`, `phone`, `address`), and permanently erasable via `DELETE /api/v1/profile` (*"Delete my data"* button in header).

## Consequences
- **Positive**: Zero PII stored in logs or database; compliant with data-minimization principles while still enabling tailored smog protection plans.
