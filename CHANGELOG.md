# Changelog

All notable changes to **Saans ("breath")** are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Conventional Commits](https://www.conventionalcommits.org/).

## [1.0.0] - 2026-11-29

### Added
- **feat(impact-engine)**: Pure Python deterministic Impact Engine (`backend/app/services/impact_engine.py`) with cited constants (`backend/app/constants.py` v2026.1.0) computing diurnal outdoor time-shift reductions, N95 fit-loss filtration ranges ($65\%\text{–}85\%$), room ACH & CADR sizing, window-sealing infiltration reductions, 24-hour time-weighted personal PM2.5 exposure scores, passenger-km transport $\text{CO}_2$ and $\text{PM}_{2.5}$ savings, and labeled Berkeley Earth cigarette-equivalence heuristics.
- **feat(ai)**: Google Gemini 2.5 Flash integration via `google-genai` SDK (`backend/app/services/gemini_service.py`) with structured JSON `response_schema`, post-generation numeric claim validator, prompt-injection defense, and SSE streaming Q&A (`/api/v1/chat`).
- **feat(google-services)**: Google Air Quality API & Google Geocoding API integration (`backend/app/services/air_service.py`), Google Cloud Firestore profile repository with anonymous Firebase Auth token verification and 30-day TTL (`backend/app/services/profile_repo.py`), Secret Manager support (`backend/app/config.py`), and Cloud Logging structured JSON formatter (`backend/app/logging_config.py`).
- **feat(resilience)**: Multi-layer fallback and Demo Mode with 24-hour winter smog datasets for Delhi, Lucknow, Kolkata, Mumbai, and Bengaluru (`backend/app/services/sample_data.py`), 15-minute `AsyncTTLCache` with request coalescing (`backend/app/services/cache.py`), and circuit-breaker HTTP client (`backend/app/services/http_client.py`).
- **feat(frontend)**: Accessible React 18 + TypeScript + Tailwind CSS PWA (`frontend/src/`) with English (`en`) and Hindi (`hi`) i18n, WCAG 2.2 AA compliance, 7:1 contrast Severe Day Mode, Simple Reading Mode, accessible forecast data-table toggle, expandable *"How was this calculated?"* drawers, RWA/school Community Action Brief with interactive $N$-household slider, and *"Delete my data"* button.
- **test(quality)**: Comprehensive `pytest` + `hypothesis` + `respx` backend suite, `vitest` + `jest-axe` frontend suite, Playwright E2E + `@axe-core/playwright` suite, and 16 golden evaluation scenarios (`evals/run_evals.py`).
- **docs(adr)**: Architecture Decision Records `0001` through `0004`, `PLAN.md`, `firestore.rules`, multi-stage non-root `Dockerfile`, `Makefile`, and GitHub Actions CI workflow (`.github/workflows/ci.yml`).
