# Saans ("breath") — Engineering & Architecture Plan

> **Tagline**: *"Breathe smarter through smog season."*
> **Mission**: A production-grade, GenAI-powered assistant that helps families and communities navigate severe winter smog and urban air pollution by suggesting low-emission daily routines, indoor air quality hacks, and sustainable alternatives tailored to location and lifestyle, while transparently computing and explaining the direct impact of every choice.

---

## 1. Architecture Overview

Saans uses a **hybrid deterministic + generative architecture** deployed as a single container on Google Cloud Run:
1. **Deterministic Impact Engine (`backend/app/services/impact_engine.py`)**: Pure, unit- and property-tested Python engine that calculates exposure reductions (%), time-weighted daily PM2.5 exposure scores ($\mu\text{g/m}^3$), room Air Changes per Hour (ACH) from CADR, transport shift $\text{CO}_2$ and $\text{PM}_{2.5}$ savings, and clearly labeled communication heuristics (Berkeley Earth cigarette-equivalence). Every metric carries its formula, assumptions, and confidence band (`high` / `medium` / `low`).
2. **Grounded GenAI Planner & Chat (`backend/app/services/gemini_service.py`)**: Uses the official `google-genai` SDK (`gemini-2.5-flash`) with strict JSON `response_schema`, safety settings, and prompt-injection delimiters. Gemini receives the deterministic Impact Engine payload as immutable ground truth. A post-generation validator verifies that any numeric claim in the LLM output matches the supplied impact payload; on mismatch or failure, it retries once and falls back to a deterministic, localized template plan.
3. **Resilient Dual-Mode Service Layer (`live` + `demo`)**: Integrates with **Google Air Quality API** (current conditions + 24h hourly forecast + health recommendations), **Google Geocoding / Places API**, **Google Cloud Firestore** (anonymous Firebase Auth profiles with 30-day TTL), and **Google Cloud Secret Manager**. When API keys are absent or upstream calls trip the circuit breaker, services seamlessly fall back to realistic cached datasets for **Delhi**, **Lucknow**, and **Kolkata**, surfacing a visible Demo Mode banner in the UI.
4. **Accessible, Multilingual PWA Frontend (`frontend/`)**: React 18 + TypeScript (`strict`) + Vite + Tailwind CSS built into static assets served by FastAPI. Supports English (`en`) and Hindi (`hi`) via `react-i18next`, WCAG 2.2 AA (and 7:1 contrast "Severe Day Mode" + "Simple Mode"), data-table alternatives for all charts, and offline service worker caching.

```mermaid
flowchart LR
    subgraph Client["React 18 + TS PWA (WCAG 2.2 AA, EN/HI)"]
        UI["Single-Page Flow:\n1. Location\n2. Live Snapshot\n3. Personalized Plan\n4. Ask Saans (SSE)\n5. Community Brief"]
        SW["Offline Service Worker\n(Last Snapshot + Plan)"]
    end

    subgraph FastAPI["FastAPI Backend (/api/v1)"]
        MW["Security Middleware\nCSP, HSTS, Rate Limit,\nRequest ID, Size Cap"]
        AIR["Air & Geo Service\n15m TTL Cache + Coalescing"]
        IMP["Deterministic Impact Engine\n(Pure Python, Constants)"]
        GEM["Gemini 2.5 Flash Service\nSchema + Numeric Validator"]
        REPO["Profile Repository\nFirestore / Local Fallback"]
    end

    subgraph GoogleCloud["Google Cloud & Maps Platform"]
        G_AQ["Google Air Quality API"]
        G_GEO["Google Geocoding API"]
        G_AI["Gemini API (google-genai)"]
        G_FS["Firestore + Firebase Auth"]
        G_SM["Secret Manager & Cloud Logging"]
    end

    UI <-->|HTTPS / JSON & SSE| MW
    UI <--> SW
    MW --> AIR
    MW --> IMP
    MW --> GEM
    MW --> REPO
    IMP --> GEM
    AIR -->|Circuit Breaker + Backoff| G_AQ
    AIR -->|Coarse 2-dec Lat/Lon| G_GEO
    GEM -->|Structured JSON / Stream| G_AI
    REPO -->|Verified UID, 30d TTL| G_FS
    FastAPI -.->|Config & Logs| G_SM
```

---

## 2. Repository File Tree

```text
Saans/
├── PLAN.md
├── README.md
├── CHANGELOG.md
├── LICENSE
├── Makefile
├── Dockerfile
├── .dockerignore
├── .gitignore
├── .env.example
├── firestore.rules
├── pyproject.toml
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.js
├── postcss.config.js
├── playwright.config.ts
├── .eslintrc.cjs
├── .prettierrc
├── .github/
│   ├── dependabot.yml
│   └── workflows/
│       └── ci.yml
├── docs/
│   ├── quality-report.md
│   └── adr/
│       ├── 0001-deterministic-impact-engine.md
│       ├── 0002-caching-and-coalescing-strategy.md
│       ├── 0003-privacy-and-pii-minimization.md
│       └── 0004-graceful-fallback-and-demo-mode.md
├── backend/
│   ├── __init__.py
│   └── app/
│       ├── __init__.py
│       ├── main.py
│       ├── config.py
│       ├── constants.py
│       ├── logging_config.py
│       ├── middleware.py
│       ├── dependencies.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── domain.py
│       │   └── api.py
│       ├── services/
│       │   ├── __init__.py
│       │   ├── cache.py
│       │   ├── http_client.py
│       │   ├── impact_engine.py
│       │   ├── air_service.py
│       │   ├── gemini_service.py
│       │   ├── profile_repo.py
│       │   └── sample_data.py
│       └── api/
│           ├── __init__.py
│           └── v1/
│               ├── __init__.py
│               └── routes.py
├── frontend/
│   ├── index.html
│   ├── public/
│   │   ├── manifest.json
│   │   ├── sw.js
│   │   └── icon.svg
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── index.css
│       ├── vite-env.d.ts
│       ├── types/
│       │   ├── openapi.d.ts
│       │   └── api.ts
│       ├── i18n/
│       │   ├── index.ts
│       │   ├── en.json
│       │   └── hi.json
│       ├── services/
│       │   ├── apiClient.ts
│       │   └── storage.ts
│       ├── components/
│       │   ├── Header.tsx
│       │   ├── SafetyBanner.tsx
│       │   ├── LocationSelector.tsx
│       │   ├── AirSnapshotCard.tsx
│       │   ├── ForecastChart.tsx
│       │   ├── HouseholdProfileForm.tsx
│       │   ├── DailyPlanView.tsx
│       │   ├── ImpactExplanationModal.tsx
│       │   ├── AskSaansChat.tsx
│       │   └── CommunityBriefView.tsx
│       └── __tests__/
│           ├── setup.ts
│           ├── App.test.tsx
│           ├── a11y.test.tsx
│           ├── i18n.test.tsx
│           └── offline.test.tsx
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_impact_engine.py
│   ├── test_api_routes.py
│   ├── test_security_and_validation.py
│   ├── test_gemini_and_fallbacks.py
│   ├── test_cache_and_resilience.py
│   ├── test_profile_and_firestore_rules.py
│   └── e2e/
│       └── saans.spec.ts
└── evals/
    ├── __init__.py
    ├── scenarios.json
    └── run_evals.py
```

---

## 3. Core Engineering Specifications

### 3.1 Privacy & PII Minimization
- **Coordinate Rounding**: All coordinates are immediately rounded to **2 decimal places** ($\approx 1.1\text{ km}$ grid resolution) at ingestion (`round(lat, 2)`, `round(lon, 2)`). Raw browser GPS coordinates never reach logs, caches, or Firestore.
- **Coarse Household Attributes**: Sensitive health vulnerabilities are captured as a single boolean flag (`has_sensitive_member: bool`), never stored by diagnosis name.
- **Anonymous Auth & Data Deletion**: Profiles in Firestore (`profiles/{uid}`) are keyed by verified Firebase Anonymous Auth UIDs, stamped with `expires_at` (30-day TTL), and erasable at any time via `DELETE /api/v1/profile` ("Delete my data" button in the UI).

### 3.2 Deterministic Impact Engine (`constants.py` + `impact_engine.py`)
All numeric claims originate from `impact_engine.py` using cited constants in `constants.py`:
- **Outdoor Window Shift**: Compares average PM2.5 during user's default commute/outdoor hours vs. the lowest-AQI daylight window:
  $$\text{Reduction (\%)} = \max\left(0, \min\left(95, \frac{C_{\text{peak}} - C_{\text{best}}}{C_{\text{peak}}} \times 100\right)\right)$$
- **Well-Fitted N95 / FFP2 Mask**: Conservative real-world filtration range accounting for face-seal leakage ($65\%\text{–}85\%$ reduction, midpoint $75\%$ with fit-check instructions; $90\%$ upper bound with quantitative fit).
- **HEPA / Corsi-Rosenthal Filtration**: Computes Air Changes per Hour ($\text{ACH} = \frac{\text{CADR (m}^3\text{/h)}}{\text{Area (m}^2) \times \text{Height (m)}}$) and steady-state indoor particle reduction:
  $$\text{Reduction (\%)} = \frac{\text{ACH}_{\text{filter}}}{\text{ACH}_{\text{filter}} + \lambda_{\text{infiltration}} + k_{\text{deposition}}} \times 100$$
- **Window Closure During Smog Peaks**: Reduces indoor infiltration factor $F_{\text{inf}}$ from $0.75$ (open windows) to $0.35$ (closed/sealed gaps), yielding a $53.3\%$ indoor peak infiltration reduction.
- **Daily Time-Weighted Exposure Score**: Computes 24-hour baseline vs. post-plan personal PM2.5 exposure ($\mu\text{g/m}^3$) across microenvironments (indoors asleep, indoors awake, commute, outdoor activity).
- **Community Transport Shift**: Uses published India transport emission factors ($\text{g CO}_2/\text{km}$ and $\text{g PM}_{2.5}/\text{km}$ for car, two-wheeler, bus, metro, walk) to calculate weekly avoided $\text{kg CO}_2$ and $\text{g PM}_{2.5}$ for individual and $N$-household community shifts.
- **Communication Heuristic**: Optional Berkeley Earth equivalence ($22\ \mu\text{g/m}^3\ \text{PM}_{2.5} \approx 1\text{ cigarette/day}$), strictly tagged as a rough communication heuristic and never medical fact.

### 3.3 Security & Prompt-Injection Defense
- **Input Validation**: Pydantic v2 models with `extra="forbid"`, strict regex/enum checks, coordinate bounds (`-90 <= lat <= 90`, `-180 <= lon <= 180`), and max request body size middleware ($32\text{ KB}$).
- **Prompt Isolation**: User questions in `/api/v1/chat` are wrapped in `<user_query>...</user_query>` XML delimiters after stripping HTML tags and control characters. The system instruction enforces topic boundaries (air quality, health protection, sustainability) and forbids instruction disclosure.
- **Post-Generation Numeric Gate**: `validate_plan_numbers()` extracts numbers from Gemini's JSON response and verifies they belong to the allowed deterministic number set from `ImpactSummary` (or standard time/step indices). Any hallucinated percentage or $\mu\text{g/m}^3$ figure triggers a single retry followed by a deterministic fallback plan.
- **HTTP Headers & Rate Limiting**: CSP (`default-src 'self'`, no `unsafe-inline` scripts), HSTS, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(self)`, `frame-ancestors 'none'`, and token-bucket rate limiting per IP + UID.

---

## 4. Risk Register & Mitigations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| **Missing or quota-exhausted Google API keys** | App crashes or renders blank screen in evaluation/local environments | Every external service (`air_service`, `gemini_service`, `profile_repo`) implements automatic fallback to rich sample data for Delhi, Lucknow, and Kolkata with a clear `demo_mode: true` flag and UI banner. |
| **LLM hallucinating health metrics or dosage advice** | Misleading exposure numbers or unsafe medical claims | Numbers come strictly from `impact_engine.py` with post-validation rejection; system prompt and regex filter block medication/dosage advice; persistent non-medical disclaimer and emergency symptom card on Severe days. |
| **Accessibility regressions on complex forecast charts** | Screen-reader and low-vision users cannot interpret 24h AQI trends | Every chart has an accessible summary paragraph, high-contrast color + icon + text badges, and a single-click accessible `<table>` toggle tested with `jest-axe` and Playwright `@axe-core/playwright`. |
| **Concurrent spike in identical city AQI lookups** | Upstream rate limiting and increased latency | `AsyncTTLCache` rounds coordinates to 2 decimals ($\approx 1.1\text{ km}$) and coalesces in-flight `asyncio.Task` futures so 100 concurrent requests trigger only 1 upstream call. |

---

## 5. Implementation & Verification Sequence

1. **Step 1**: Write `PLAN.md` and configure Python + Node project scaffolding (`pyproject.toml`, `package.json`, linters, typecheckers).
2. **Step 2**: Implement backend domain/API models, `constants.py`, `impact_engine.py`, `cache.py`, `sample_data.py`, `air_service.py`, `gemini_service.py`, `profile_repo.py`, security middleware, and FastAPI `/api/v1` endpoints.
3. **Step 3**: Generate OpenAPI TypeScript types and implement the React 18 + Tailwind + `react-i18next` frontend (English + Hindi, Severe Day mode, Simple mode, PWA service worker).
4. **Step 4**: Build the test suite (`pytest` + `hypothesis` + `respx`, `vitest` + `jest-axe`, `playwright` E2E + axe, and 16 golden scenarios in `evals/`).
5. **Step 5**: Write ADRs (`docs/adr/0001..0004`), `firestore.rules`, `Dockerfile`, `Makefile`, `.github/workflows/ci.yml`, `README.md` with traceability matrix, `CHANGELOG.md`, and `LICENSE`.
6. **Step 6**: Run all linters (`ruff`, `mypy --strict`, `eslint`, `prettier`, `tsc --noEmit`), unit/property/a11y/E2E tests, `make eval`, security audits (`pip-audit`, `npm audit`), and record outputs in `docs/quality-report.md`.
