# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Security & Privacy Architecture Summary

Saans ("breath") is designed with **privacy-by-default** and **defense-in-depth** across all layers:

1. **Zero Secrets in Repository**:
   - All API keys (`GEMINI_API_KEY`, `GOOGLE_AIR_QUALITY_API_KEY`, `GOOGLE_MAPS_API_KEY`) are read server-side from environment variables or Google Cloud Secret Manager (`backend/app/config.py`).
   - `.gitignore` and `.dockerignore` block `.env`, service account JSONs, and local profile caches.

2. **PII Minimization & Coarse Location Rounding**:
   - Coordinates are rounded to **2 decimal places** ($\approx 1.1\text{ km}$ grid resolution) at both client (`roundCoordinate`) and Pydantic ingestion boundaries (`CoarseLocation.enforce_two_decimals`).
   - Health sensitivity is stored only as a coarse boolean flag (`has_sensitive_member`), never by diagnosis name.
   - Structured JSON logging (`backend/app/logging_config.py`) explicitly strips `_FORBIDDEN_LOG_KEYS` (`has_sensitive_member`, `authorization`, `token`, `api_key`, `raw_lat`, `raw_lon`, `body`).
   - Stored profiles carry a **30-day TTL** (`expires_at_iso`) and can be permanently erased at any time via `DELETE /api/v1/profile` (*"Delete my data"* button in UI).

3. **Prompt-Injection & Hallucination Defense**:
   - User input in `/api/v1/chat` is stripped of HTML tags, validated against domain scope and medication-dosage guardrails, and isolated inside `<user_query>` XML delimiters.
   - `gemini-2.5-flash` receives the deterministic `ImpactSummary` as immutable ground truth. Every numeric claim in the LLM response is post-validated against `extract_allowed_numbers()`; any ungrounded number triggers a retry followed by a deterministic template fallback.
   - All model text is rendered strictly as plain text in React (no `dangerouslySetInnerHTML`).

4. **Strict HTTP Security Headers & Rate Limiting**:
   - `Content-Security-Policy`: `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'` (zero `unsafe-inline` or `unsafe-eval`).
   - `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(self)`.
   - Per-IP + per-UID token-bucket rate limiting (`429 Too Many Requests`) and $32\text{ KB}$ request body limit (`413 Payload Too Large`).

## Reporting a Vulnerability

If you discover a security or privacy vulnerability in Saans:
- Please open a private security advisory on the GitHub repository (`https://github.com/Saatvik-G/Saans/security/advisories/new`) rather than a public issue.
- Include steps to reproduce, affected endpoint or component, and potential impact.
- We aim to acknowledge reports within 48 hours and ship a verified patch within 7 days.
