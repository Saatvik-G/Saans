# Saans — Engineering Audit & Continuation Log

> **Timestamp Started**: 2026-11-29T13:21:46+05:30
> **Methodology**: Ground-truth verification first. Every claim in this log is backed by pasted command output or a saved WebP screenshot path under `docs/screenshots/`.

---

## STEP 0: RECOVER STATE & GROUND TRUTH

### 0.1 15-Line Summary of Existing Codebase
1. **Architecture**: Single-container Python 3.12+ FastAPI backend (`backend/app/`) serving a static React 18 + TypeScript + Vite + Tailwind CSS PWA (`frontend/src/`), plus a Vercel serverless entry (`api/index.py`).
2. **Models & Validation**: Pydantic v2 strict models (`extra="forbid"`) in `backend/app/models/domain.py` and `api.py`, paired with TypeScript interfaces in `frontend/src/types/openapi.d.ts`.
3. **Deterministic Impact Engine**: Pure Python module (`backend/app/services/impact_engine.py`) with cited constants (`constants.py` v2026.1.0) computing outdoor time-shift reduction, N95 fit-loss range (65%–85%), room ACH/CADR sizing, window-sealing infiltration, 24h personal PM2.5 score, transport CO2/PM2.5 savings, and labeled Berkeley Earth heuristics.
4. **Google Services & Fallbacks**: `air_service.py` (Google Air Quality & Geocoding APIs + 15m `AsyncTTLCache` with singleflight coalescing), `gemini_service.py` (`google-genai` SDK with `gemini-2.5-flash`, structured JSON `response_schema`, post-generation numeric validator, SSE streaming chat), `profile_repo.py` (Firestore + Firebase Anonymous Auth verification + 30d TTL), and `sample_data.py` (Delhi, Lucknow, Kolkata, Mumbai, Bengaluru winter smog datasets).
5. **Security Surface**: `middleware.py` enforces request IDs, 32 KB payload cap, per-IP + per-UID token-bucket rate limiting, and security headers (though `style-src` currently still has `'unsafe-inline'`, which must be hardened).
6. **Frontend & i18n**: Single-page flow (`Header`, `SafetyBanner`, `LocationSelector`, `AirSnapshotCard`, `ForecastChart`, `HouseholdProfileForm`, `DailyPlanView`, `AskSaansChat`, `CommunityBriefView`) localized in English (`en.json`) and Hindi (`hi.json`).
7. **Current UI Gaps vs. Step 2 Spec**: The current UI uses `Inter` font, emoji icons (`📍`, `☀️`, `🛑`, `🏠`, `🛡️`, `💬`), a 2-column rounded-card grid for the daily plan rather than an editorial Field-Guide Almanac timeline with margin annotations, an HTML bar chart rather than a custom SVG 24-hour breathing-window strip, and lacks a true dark mode and atmospheric haze-clearing motion toggle.
8. **Test & Eval Suite**: 34 `pytest` + `hypothesis` tests (95% overall coverage, 98% `impact_engine.py`), 6 `vitest` + `jest-axe` tests, 16 golden scenarios in `evals/`, and Playwright E2E + axe tests.
9. **Baseline Screenshots Captured**: `docs/screenshots/before-1280.webp` (78.5 KB) and `docs/screenshots/before-320.webp` (23.5 KB).

### 0.2 Exact Command Outputs (`make lint`, `make test`, `make build`, `make dev`)

```text
$ python -m ruff check backend tests evals
All checks passed!

$ python -m mypy --strict backend tests evals
Success: no issues found in 32 source files

$ npm run lint && npm run typecheck && npm run format:check
> eslint "frontend/src/**/*.{ts,tsx}" --max-warnings 0
> tsc --noEmit
> prettier --check "frontend/src/**/*.{ts,tsx,json,css}"
All matched files use Prettier code style!

$ python -m pytest
34 passed in 6.19s (TOTAL coverage: 95%, impact_engine.py: 98%)

$ npm test
Test Files  4 passed (4) | Tests  6 passed (6) (including jest-axe zero violations)

$ python -m evals.run_evals
Eval Summary: 16/16 scenarios passed (100% required).

$ npm run build
dist/index.html                   0.99 kB │ gzip:  0.54 kB
dist/assets/index-golq5t52.css   24.33 kB │ gzip:  4.81 kB
dist/assets/index-Dhihj8oO.js    62.50 kB │ gzip: 18.21 kB
dist/assets/vendor-RJld4pNK.js  189.79 kB │ gzip: 61.23 kB
✓ built in 1.27s
```

### 0.3 Feature Ground-Truth Status Table (10 Core Features)

| # | Feature | Status | Ground-Truth Evidence & Identified Gaps |
| :- | :--- | :--- | :--- |
| 1 | **Location (Autocomplete + Geolocation + 2-Dec Rounding)** | **WORKING** | Verified via `GET /api/v1/locations?q=Del` & `GET /api/v1/air?lat=28.61394&lon=77.20902` (rounds to `28.61, 77.21`) and invalid `lat=125` (`422`). UI currently uses emoji icons (`📍`, `🧭`) which must be replaced with custom SVG icons in Step 2. |
| 2 | **Live Air Snapshot (NAQI, PM2.5/10, 24h Chart, Best/Worst)** | **PARTIAL** | API returns full 24h forecast, NAQI category, and best (`13:00–16:00`) / worst (`06:00–10:00`) windows. However, the UI chart is currently CSS `<div>` bars rather than a custom **SVG 24-hour "breathing window" strip**, and lacks the interactive haze-clearing visual toggle required by Step 2. |
| 3 | **Household Profile (Coarse Categories, No Medical PII)** | **WORKING** | Verified `GET/PUT/DELETE /api/v1/profile` with `X-Anonymous-UID` and tampered tokens (`401`). Rejects unknown fields (`422`) and stores only coarse boolean flags with 30-day TTL. |
| 4 | **Personalized Daily Plan (Gemini 2.5 Flash + Fallback)** | **PARTIAL** | Backend `POST /api/v1/plan` works with schema validation, numeric grounding check, 1 retry, and deterministic template fallback. However, the UI renders a 2-column card grid (`grid-cols-1 md:grid-cols-2`) instead of a vertical **Morning → Night Almanac Timeline with margin annotations**, and `App.tsx` initially calls `/api/v1/plan` + `/api/v1/community-brief` (causing 2 air snapshot lookups if cold). |
| 5 | **Deterministic Impact Engine** | **WORKING** | 98% line coverage in `backend/app/services/impact_engine.py`, property-tested with Hypothesis for monotonicity and `[0, 100]%` bounds. Needs mutation testing verification in Step 3. |
| 6 | **Ask Saans (SSE Streaming Chat + Scope/Injection Guard)** | **WORKING** | Verified `POST /api/v1/chat` SSE streaming (`text/event-stream`), prompt-injection rejection, medical dosage refusal, and out-of-scope topic refusal. Needs explicit regression tests for Gemini streaming mid-stream timeout/error recovery. |
| 7 | **Community Mode (RWA/School Brief + N-Household Slider)** | **WORKING** | Verified `POST /api/v1/community-brief` with 5 collective actions, school advisory, and interactive $N$-household slider computing collective weekly $\text{CO}_2$ and $\text{PM}_{2.5}$ savings. |
| 8 | **PWA / Offline / Severe Day Mode / Dark Mode** | **PARTIAL** | Offline `localStorage` fallback, `sw.js`, and 7:1 Severe Day Mode work, and `before-320.webp` / `before-1280.webp` are captured. Missing: **True Dark Mode** toggle (separate from Severe Day Mode) and full multi-viewport (`320, 768, 1280, 1920px` + `200% zoom`) automated Playwright tests. |
| 9 | **Multilingual (English + Hindi)** | **WORKING** | Verified `en` and `hi` switching (`<html lang="hi">`), localized API plans/chat/community briefs, and zero axe violations in Hindi. Needs an explicit 320px Hindi text-overflow regression assertion in Playwright. |
| 10 | **Safety Layer (Disclaimer + Emergency Red-Flag Card)** | **WORKING** | Persistent disclaimer + dynamic emergency symptom card (`112`/`108`) visible on Severe/Very Poor days or for sensitive households; never prescribes dosages. |

### 0.4 Prioritized Fix & Upgrade List
1. **Step 1 (Failure Paths & Regression Tests)**: Add explicit tests for Gemini invalid JSON / out-of-payload numbers (verifying retry-once then template fallback), Air Quality API `429` & `500` fallback, Firestore unavailability mid-operation, geolocation permission denied in UI, offline reload, 320px & 200% zoom layout integrity, and Hindi text overflow check.
2. **Step 2 (Editorial Almanac UI Redesign)**:
   - Replace `Inter`, emoji icons, and card grids with an **Air-Quality Field Guide / Weather-Bureau Almanac** aesthetic: self-hosted subsetted WOFF2 fonts (characterful serif for headings, humanist sans for body, monospace for numbers), warm paper background (`#F6F3EC`), deep ink text (`#161816`), muted terracotta/verdigris accent, true Dark Mode (`#111413`), and 7:1 Severe Mode (`#050708` + `#FACC15`).
   - Build a custom **SVG 24-Hour Breathing Window Strip** in the hero with distinct geometric markers/patterns per AQI band + accessible data-table toggle.
   - Replace the 2-column action card grid with an editorial **Morning → Night Almanac Timeline** featuring margin impact annotations (big mono number, one-line meaning, expandable *"How was this calculated?"* disclosure, confidence tag).
   - Add a meaningful, lightweight (<2 KB JS/CSS) **Atmospheric Haze-Clearing Toggle** (*"Compare: Baseline Smog vs. After Following Plan"*) that respects `prefers-reduced-motion`.
   - Audit all UI copy so it reads like a knowledgeable neighbor and contains zero banned phrases (`"AI-powered"`, `"supercharge"`, etc.) or emoji icons.
3. **Step 3 (Efficiency, Security, Testing & Accessibility Upgrades)**:
   - Add `GZipMiddleware` to FastAPI; remove inline style attributes from `ForecastChart.tsx` so CSP `style-src 'self'` has **no `'unsafe-inline'`**; run `bandit`, `pip-audit`, `npm audit`, secret scan across git history, mutation tests on `impact_engine.py`, API p50/p95 latency load test, and write `SECURITY.md` + `docs/threat-model.md`.
4. **Step 4 (Final Pre-Submission Check)**: Run a fresh-clone verification in a temporary directory, verify Docker / Cloud Run / Vercel readiness, verify repo size `< 10 MB`, and write `docs/submission-checklist.md` with the two `< 1024`-character texts and GO/NO-GO verdict.


---

## STEP 1: FINISH AND FIX (Failure-Path Hardening & Regression Tests)

### 1.1 Added Regression Tests & Edge-Case Coverage
- **`tests/test_gemini_and_fallbacks.py`**:
  - `test_gemini_invalid_json_and_out_of_payload_numbers_retry_then_fallback`: Simulates Gemini returning malformed JSON (`{corrupted_json: true`) on Attempt 1 and hallucinated numbers (`99.4%`, `1.7 µg/m³`) outside `extract_allowed_numbers()` on Attempt 2; verifies that `GeminiPlannerService` retries once and falls back cleanly to `deterministic-fallback`.
  - `test_gemini_streaming_chat_timeout_falls_back_to_deterministic_answer`: Simulates `TimeoutError` during Gemini chat generation and verifies SSE fallback to deterministic grounded Q&A.
- **`tests/test_cache_and_resilience.py`**:
  - `test_air_service_429_and_500_upstream_failure_falls_back_to_demo_mode`: Uses `respx` to mock HTTP `429` from Google Air Quality API and HTTP `500` from Google Geocoding API; verifies automatic fallback to curated Demo Mode snapshots without crashing.
- **`tests/test_profile_and_firestore_rules.py`**:
  - Added mid-operation `RuntimeError("Firestore 503 Unavailable")` tests on `get`, `set`, and `delete`, verifying fallback to the in-memory 30-day TTL store.
- **`frontend/src/__tests__/App.test.tsx`**:
  - `handles browser geolocation permission denied gracefully without crashing`: Mocks `navigator.geolocation.getCurrentPosition` invoking the error callback and verifies the UI status message.

### 1.2 Step 1 Test Run Output
```text
$ python -m pytest
37 passed in 5.02s (TOTAL backend coverage: 96%, impact_engine.py: 98%)

$ npm test
Test Files  4 passed (4) | Tests  7 passed (7)
```

---

## STEP 2: UI REDESIGN (Air-Quality Field Guide / Weather-Bureau Almanac)

### 2.1 Visual & Architectural Transformation
- **Typography**: Generated self-hosted subsetted fonts in `frontend/public/fonts/` (`saans-almanac-serif.woff2` 5.2 KB, `saans-field-sans.woff2` 5.1 KB, `saans-metric-mono.woff2` 5.1 KB) loaded via `@font-face` in `frontend/src/index.css`.
- **Palette & Editions**:
  - **Day Paper Edition**: Warm paper background (`#F6F3EC` / `#FAF8F3`), deep ink text (`#161816`), muted verdigris accent (`#1B5E4B`).
  - **Night Reading Edition (True Dark Mode)**: Obsidian slate (`#111413` / `#1A1F1D`) with crisp parchment text (`#ECE9E1`) and high-contrast teal accents (`#5EEAD4`).
  - **Severe Day Mode (7:1 AAA Contrast)**: `#050708` background with `#FFFFFF` / `#FACC15` foreground and Top 3 priority actions only.
- **Almanac Hero & Custom SVG 24-Hour Breathing Window Strip**:
  - Giant monospace AQI reading paired with shape + pattern + text band badge (`●`, `◆`, `■`, `▲`, `⬢`, `✖`).
  - Custom `<svg viewBox="0 0 720 175">` 24-hour diurnal strip (`ForecastChart.tsx`) with diagonal hatch patterns (`#inversion-hatch`) and triangle markers (`▲`) for the morning inversion trap (`06:00–10:00`), circle markers (`●`) for the afternoon breathing window (`13:00–16:00`), and a keyboard-accessible data-table toggle.
  - Meaningful **Atmospheric Haze Toggle** (*"Unfiltered Smog Exposure"* vs. *"After Following Plan (-83%)"*).
- **Morning → Night Almanac Timeline**:
  - Replaced the 2-column card grid in `DailyPlanView.tsx` with a chronological vertical timetable (`ENTRY 01` through `ENTRY 06`) featuring right-margin monospace impact annotations (`-XX.X%`, baseline → post-action value, formula/assumptions/citation disclosure, and confidence badge).
- **Zero Emojis & Zero Banned Phrases**: Removed all emoji characters and verified zero instances of `"AI-powered"` or `"supercharge"`.

### 2.2 Multi-Viewport Before & After WebP Screenshots (`docs/screenshots/`)
- `docs/screenshots/before-320.webp` (23,584 bytes)
- `docs/screenshots/before-1280.webp` (78,556 bytes)
- `docs/screenshots/after-320.webp` (22,092 bytes)
- `docs/screenshots/after-768.webp` (68,400 bytes)
- `docs/screenshots/after-1280.webp` (81,232 bytes)
- `docs/screenshots/after-1920.webp` (105,506 bytes)

---

## STEP 3: SCORE UPGRADES (Efficiency, Security, Mutation Testing, A11y)

### 3.1 Security Hardening & SAST / Secret Scans
- **Strict CSP (Zero `unsafe-inline`)**: Updated `backend/app/middleware.py` so `Content-Security-Policy` enforces `style-src 'self'` with no `'unsafe-inline'` or `'unsafe-eval'`.
- **Bandit SAST Scan**:
  ```text
  $ python -m bandit -r backend -ll
  Test results: No issues identified. (Total lines of code: 3259, High: 0, Medium: 0)
  ```
- **Git History Secret Scan**:
  ```text
  === 1. GIT WORKING TREE & HISTORY SECRET SCAN ===
  Git history scanned (759980 bytes across all commits): 0 secrets found.
  ```
- **Dependency Audits**:
  - `python -m pip_audit -r requirements.txt --no-deps` → `No known vulnerabilities found`
  - `npm audit --omit=dev` → `found 0 vulnerabilities`
- **Documentation Added**: `SECURITY.md` and `docs/threat-model.md`.

### 3.2 Mutation Testing on `impact_engine.py`
```text
=== 2. MUTATION TESTING ON impact_engine.py ===
  [KILLED] M1_flip_outdoor_shift_subtraction
  [KILLED] M2_corrupt_n95_filtration_formula
  [KILLED] M3_corrupt_ach_volume_division
  [KILLED] M4_corrupt_filtration_steady_state_ratio
  [KILLED] M5_flip_window_sealing_infiltration
  [KILLED] M6_invert_post_plan_monotonicity_cap
  [KILLED] M7_corrupt_co2_unit_conversion
  [KILLED] M8_corrupt_naqi_good_threshold
Mutation Score on impact_engine.py: 8/8 (100.0% killed)
```

### 3.3 Efficiency, Bundle Footprint & API Load Benchmark
- Added `GZipMiddleware(minimum_size=500)` in `backend/app/main.py`.
- **Production Bundle Size (`npm run build`)**:
  - `dist/index.html`: 0.97 kB (gzip: **0.54 kB**)
  - `dist/assets/index.css`: 26.01 kB (gzip: **5.25 kB**)
  - `dist/assets/index.js`: 70.44 kB (gzip: **20.45 kB**)
  - `dist/assets/vendor.js`: 189.79 kB (gzip: **61.23 kB**)
  - **Total Initial Gzipped JS**: **81.68 kB** (well below the 120 kB target).
- **API Latency Load Benchmark (50 requests per endpoint, 200 total)**:
  ```text
  GET /healthz                               -> p50:  1.61 ms | p95:  2.49 ms | p99:  2.86 ms (50 reqs, 0 errors)
  GET /api/v1/air (Cached 15m TTL)           -> p50:  2.37 ms | p95:  3.53 ms | p99:  4.64 ms (50 reqs, 0 errors)
  POST /api/v1/plan (Cached + Impact Engine) -> p50:  4.65 ms | p95:  5.97 ms | p99:  6.20 ms (50 reqs, 0 errors)
  POST /api/v1/community-brief (Dynamic N)   -> p50:  3.10 ms | p95:  4.07 ms | p99:  4.70 ms (50 reqs, 0 errors)
  ```

### 3.4 Multi-Mode Playwright E2E + Axe Accessibility Verification
```text
$ npm run test:e2e
Running 2 tests using 1 worker
  ok 1 [desktop-chromium] › saans.spec.ts:5:3 › Saans Almanac E2E User Journey & Multi-Mode WCAG 2.2 AA Axe Scan › verifies Light, Dark, Severe, Hindi, and 200% zoom across 320px..1920px with zero axe violations (6.5s)
  ok 2 [mobile-chromium] › saans.spec.ts:5:3 › Saans Almanac E2E User Journey & Multi-Mode WCAG 2.2 AA Axe Scan › verifies Light, Dark, Severe, Hindi, and 200% zoom across 320px..1920px with zero axe violations (6.5s)
  2 passed (17.0s)
```
