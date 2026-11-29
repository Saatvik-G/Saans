# Saans ("breath") — Breathe Smarter Through Smog Season

> **Citizen Air-Quality Field Almanac & Deterministic Impact Engine.**
> A GenAI-powered assistant (`gemini-2.5-flash` via `google-genai`) grounded in a pure-Python mass-balance and transport-emission Impact Engine that helps families, schools, and Resident Welfare Associations (RWAs) navigate winter smog with low-emission daily routines, indoor air quality hacks, and sustainable alternatives.

[![License: MIT](https://img.shields.io/badge/License-MIT-teal.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](pyproject.toml)
[![React 18 + TypeScript](https://img.shields.io/badge/Frontend-React_18_%2B_TS_Strict-0f766e.svg)](package.json)
[![WCAG 2.2 AA](https://img.shields.io/badge/Accessibility-WCAG_2.2_AA_%2F_jest--axe-emerald.svg)](frontend/src/__tests__/a11y.test.tsx)

---

## 1. Run in Demo Mode in 3 Commands (< 2 Minutes)

Saans runs out-of-the-box in **Demo Mode** without API keys (using reference CPCB/Google Air Quality diurnal datasets for Delhi, Lucknow, Kolkata, Mumbai, and Bengaluru) and activates live Google APIs automatically when keys are set in `.env`:

```bash
# 1. Install Python (3.12+) & Node (20+) dependencies
pip install -e ".[dev]" && npm install

# 2. Build the React 18 + TypeScript frontend into frontend/dist
npm run build

# 3. Start the FastAPI server at http://127.0.0.1:8080
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8080
```

*(Or simply run `make setup && npm run build && make dev` on systems with GNU Make.)*

---

## 2. Repository Code Map

Every source module is single-purpose and kept under 250 lines:

```text
Saans/
├── backend/app/
│   ├── main.py                      # FastAPI entrypoint, /healthz, /readyz, SPA static mount
│   ├── config.py                    # Pydantic settings + Google Cloud Secret Manager resolver
│   ├── constants.py                 # Versioned physical, CADR/ACH, & WRI/ARAI emission constants
│   ├── errors.py                    # Centralized SaansError hierarchy (401, 413, 429, 503)
│   ├── middleware.py                # CSP, HSTS, 32 KB body cap, request ID, token-bucket limiter
│   ├── dependencies.py              # FastAPI lru_cache singletons for services & TTL caches
│   ├── logging_config.py            # Cloud Logging structured JSON formatter with PII scrubbing
│   ├── api/v1/routes.py             # REST & SSE endpoints (/locations, /air, /plan, /chat, /community-brief, /profile)
│   ├── models/
│   │   ├── domain.py                # Core domain enums & Pydantic v2 models (extra="forbid", 2-decimal coords)
│   │   └── api.py                   # Request/response contract models
│   └── services/
│       ├── impact_engine.py         # Pure Python deterministic exposure, N95, CADR, & window-sealing math
│       ├── exposure_calculator.py   # 24h microenvironment dose, transport CO2/PM2.5 & cigarette heuristic
│       ├── gemini_service.py        # Gemini 2.5 Flash structured output, retry gate, & SSE streaming
│       ├── gemini_prompts.py        # LLM JSON response schemas, XML-delimited prompts, & ground-truth merger
│       ├── grounding_validator.py   # Prompt-injection guardrails, HTML sanitizer, & numeric claim validator
│       ├── chat_responder.py        # Deterministic bilingual Q&A responder & medical/scope refusal messages
│       ├── plan_templates.py        # Deterministic English/Hindi daily plan & clinical emergency card builder
│       ├── plan_copy_hi.py          # Localized Hindi plan action templates
│       ├── community_service.py     # RWA & school Neighborhood Action Brief builder (N-household scaling)
│       ├── air_service.py           # Google Air Quality & Geocoding API client with 15m cache & fallback
│       ├── sample_data.py           # Diurnal boundary-layer reference profiles for Indian cities
│       ├── profile_repo.py          # Firebase Anonymous Auth verification + Firestore / 30d TTL memory repo
│       ├── cache.py                 # AsyncTTLCache with in-flight request coalescing & weak ETag generation
│       └── http_client.py           # Shared httpx.AsyncClient with exponential backoff & circuit breaker
├── frontend/src/
│   ├── App.tsx                      # Top-level Air-Quality Field Almanac layout wrapped in ErrorBoundary
│   ├── hooks/
│   │   ├── useSaansAlmanac.ts       # Application state, dark/severe/simple mode toggles, offline cache sync
│   │   ├── useLocationSearch.ts     # City autocomplete & coarse 2-decimal browser geolocation hook
│   │   └── useAskSaans.ts           # SSE streaming chat lifecycle hook
│   ├── components/                  # Focused presentational views (<= 175 lines each, WCAG 2.2 AA)
│   │   ├── Header.tsx & HeaderToolbar.tsx
│   │   ├── SafetyBanner.tsx & ErrorBoundary.tsx
│   │   ├── LocationSelector.tsx & CitySuggestionList.tsx
│   │   ├── AirSnapshotCard.tsx, HazeToggle.tsx & SnapshotMetricsGrid.tsx
│   │   ├── ForecastChart.tsx, BreathingWindowStrip.tsx & ForecastDataTable.tsx
│   │   ├── HouseholdProfileForm.tsx, ProfileFormFields.tsx & ProfileFlagsFieldset.tsx
│   │   ├── DailyPlanView.tsx, PlanImpactLedger.tsx & TimelineActionRow.tsx
│   │   ├── ImpactExplanationModal.tsx
│   │   ├── AskSaansChat.tsx & ChatLog.tsx
│   │   └── CommunityBriefView.tsx & CommunityResolutionsList.tsx
│   ├── services/                    # apiClient.ts (typed fetch + SSE reader) & storage.ts (localStorage + rounding)
│   ├── utils/                       # theme.ts (canonical light/dark/severe mode tokens) & aqiStyles.ts
│   └── i18n/                        # English (en.json) & Hindi (hi.json) translations
├── tests/                           # 37 pytest + hypothesis + respx backend tests & Playwright E2E axe suite
└── evals/                           # 16 golden scenario evaluation suite (evals/run_evals.py)
```

---

## 3. Problem Statement Traceability Matrix

| Problem Statement Clause | Feature & Implementation | Verification Evidence |
| :--- | :--- | :--- |
| **Navigate severe winter smog & urban air pollution** | **3-Second Verdict & Diurnal Strip**: Shows current NAQI using **color + geometric symbol + text**, **Best Outdoor Window** (`13:00–16:00`), and **Worst Smog Trap** (`06:00–10:00`) with accessible table toggle ([`AirSnapshotCard.tsx`](frontend/src/components/AirSnapshotCard.tsx), [`ForecastChart.tsx`](frontend/src/components/ForecastChart.tsx)) | [`docs/screenshots/after-1280.webp`](docs/screenshots/after-1280.webp), [`tests/test_api_routes.py`](tests/test_api_routes.py) |
| **Suggest low-emission daily routines** | **Commute & Daytime Timetable**: Mode shift (`car/two_wheeler → metro`), off-peak timing, zero-idling at signals, WFH on Severe days ([`impact_engine.py`](backend/app/services/impact_engine.py), [`plan_templates.py`](backend/app/services/plan_templates.py)) | [`tests/test_impact_engine.py`](tests/test_impact_engine.py), [`evals/run_evals.py`](evals/run_evals.py) |
| **Indoor air quality hacks** | **Budget-Tiered Filtration & Sealing**: ₹0 window gap sealing & wet-mopping, Low-budget DIY box-fan + MERV-13/HEPA (Corsi-Rosenthal), Moderate room CADR sizing (4.8 ACH) + explicit **indoor houseplant myth check** ([`DailyPlanView.tsx`](frontend/src/components/DailyPlanView.tsx)) | [`docs/screenshots/after-768.webp`](docs/screenshots/after-768.webp), [`frontend/src/__tests__/App.test.tsx`](frontend/src/__tests__/App.test.tsx) |
| **Sustainable alternatives** | **Clean Cooking & Neighbourhood Brief**: `biomass/lpg → induction` + exhaust ventilation; printable RWA/School brief with $N$-household slider & electric heaters for night guards ([`community_service.py`](backend/app/services/community_service.py), [`CommunityBriefView.tsx`](frontend/src/components/CommunityBriefView.tsx)) | [`docs/screenshots/after-1920.webp`](docs/screenshots/after-1920.webp), [`tests/test_api_routes.py`](tests/test_api_routes.py) |
| **Tailored to location and lifestyle** | **Coarse 2-Decimal Grid & Household Ledger**: City search + opt-in GPS rounded to 2 decimals ($\approx 1.1\text{ km}$) + coarse profile (household size, children $<5$, elderly, sensitive flag, commute mode/km, room sq ft, fuel, budget) ([`LocationSelector.tsx`](frontend/src/components/LocationSelector.tsx), [`HouseholdProfileForm.tsx`](frontend/src/components/HouseholdProfileForm.tsx)) | [`docs/screenshots/after-320.webp`](docs/screenshots/after-320.webp), [`tests/test_cache_and_resilience.py`](tests/test_cache_and_resilience.py) |
| **Clearly explaining the direct impact of choices** | **Deterministic Impact Engine & Formula Drawers**: Before/after 24h $\text{PM}_{2.5}$ ($\mu\text{g/m}^3$), per-action reduction (%) with confidence bands, weekly $\text{kg CO}_2$ & $\text{g PM}_{2.5}$ saved, labeled Berkeley Earth heuristic, and expandable *"How was this calculated?"* drawers ([`ImpactExplanationModal.tsx`](frontend/src/components/ImpactExplanationModal.tsx)) | [`tests/test_impact_engine.py`](tests/test_impact_engine.py), [`tests/test_gemini_and_fallbacks.py`](tests/test_gemini_and_fallbacks.py) |

---

## 4. Google Services & Environment Variables

Copy [`.env.example`](.env.example) to `.env` to enable live Google Cloud integrations (all keys remain server-side):

| Variable | Google Service | Role in Saans |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | **Google Gemini API (`google-genai` SDK)** | Calls `gemini-2.5-flash` with strict Pydantic `response_schema` (`POST /api/v1/plan`) and SSE streaming (`POST /api/v1/chat`). Validated by [`grounding_validator.py`](backend/app/services/grounding_validator.py) against deterministic Impact Engine numbers. |
| `GOOGLE_AIR_QUALITY_API_KEY` | **Google Air Quality API** | Queries `currentConditions:lookup` with `LOCAL_AQI` (India NAQI), `POLLUTANT_CONCENTRATION` ($\text{PM}_{2.5}, \text{PM}_{10}$), and `HEALTH_RECOMMENDATIONS`. Cached 15 min per $\approx 1.1\text{ km}$ cell. |
| `GOOGLE_MAPS_API_KEY` | **Google Geocoding API** | Powers location search (`GET /api/v1/locations`), rounding coordinates to 2 decimal places before caching or returning. |
| `GCP_PROJECT_ID` | **Cloud Firestore & Firebase Auth** | Verifies Firebase Anonymous Auth Bearer tokens and stores coarse profiles (`GET/PUT/DELETE /api/v1/profile`) with a 30-day TTL enforced by [`firestore.rules`](firestore.rules). |
| `ENABLE_SECRET_MANAGER` | **Cloud Secret Manager & Cloud Logging** | Resolves API keys from `projects/<id>/secrets/<name>/versions/latest` on Cloud Run and emits structured JSON logs ([`logging_config.py`](backend/app/logging_config.py)). |

---

## 5. Verification, Testing & Cloud Run Deployment

```bash
# Linters & strict typecheckers (ruff, mypy --strict, eslint, tsc --noEmit, prettier)
python -m ruff check backend tests evals && python -m mypy backend tests evals
npm run lint && npm run typecheck && npm run format:check

# Unit, property-based (Hypothesis), a11y (jest-axe), and 16 golden scenario evals
python -m pytest && npm test && python -m evals.run_evals

# Playwright E2E + @axe-core/playwright WCAG 2.2 AA scan (desktop & mobile, EN & HI)
npm run test:e2e

# Deploy multi-stage non-root container to Google Cloud Run
make deploy GCP_PROJECT_ID=your-gcp-project-id GCP_REGION=asia-south1
```

---

## 6. Safety, Privacy & Limitations

- **General Wellness Guidance Only (Not Medical Advice)**: Saans never diagnoses medical conditions or recommends medications or dosages. Follow your clinician's action plan and call emergency services (`112` / `108`) if red-flag symptoms appear.
- **Privacy by Design**: Coordinates are truncated to 2 decimals ($\approx 1.1\text{ km}$) at ingestion; health sensitivity is a single coarse boolean (`has_sensitive_member`); clicking **"Delete my data"** erases server and browser storage immediately. See [`SECURITY.md`](SECURITY.md) and [`docs/adr/`](docs/adr/) for architectural details.
