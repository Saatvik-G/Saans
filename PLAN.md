# Saans ("breath") — Engineering & Architecture Plan

> **Tagline**: *"Breathe smarter through smog season."*
> **Mission**: A production-grade, GenAI-powered assistant that helps families and communities navigate severe winter smog and urban air pollution by suggesting low-emission daily routines, indoor air quality hacks, and sustainable alternatives tailored to location and lifestyle, while transparently computing and explaining the direct impact of every choice.

---

## 1. Architecture Overview

Saans uses a **hybrid deterministic + generative architecture** deployed as a single container on Google Cloud Run (or serverless via Vercel):
1. **Deterministic Impact Engine (`impact_engine.py` + `exposure_calculator.py`)**: Pure, unit- and property-tested Python engine that calculates exposure reductions (%), time-weighted 24-hour $\text{PM}_{2.5}$ exposure scores ($\mu\text{g/m}^3$), room Air Changes per Hour (ACH) from CADR, transport shift $\text{CO}_2$ and $\text{PM}_{2.5}$ savings, and clearly labeled communication heuristics (Berkeley Earth cigarette-equivalence). Every metric carries its formula, assumptions, citation, and confidence band (`high` / `medium` / `low`).
2. **Grounded GenAI Planner & Chat (`gemini_service.py` + `gemini_prompts.py` + `grounding_validator.py`)**: Uses the official `google-genai` SDK (`gemini-2.5-flash`) with strict JSON `response_schema`, safety settings, and XML prompt-injection delimiters. Gemini receives the deterministic Impact Engine payload as immutable ground truth. A post-generation validator (`validate_numeric_claims_in_text`) verifies that every unit-qualified numeric claim in the LLM output matches the supplied impact payload; on mismatch or failure, it retries once and falls back to a deterministic localized plan (`plan_templates.py` + `plan_copy_hi.py`).
3. **Resilient Dual-Mode Service Layer (`live` + `demo`)**: Integrates with **Google Air Quality API** (`air_service.py`), **Google Geocoding API**, **Google Cloud Firestore** (`profile_repo.py` with anonymous Firebase Auth and 30-day TTL), and **Google Cloud Secret Manager** (`config.py`). When API keys are absent or upstream calls trip the circuit breaker (`http_client.py`), services seamlessly fall back to realistic diurnal datasets (`sample_data.py`), surfacing a visible Demo Mode banner in the UI.
4. **Accessible, Multilingual PWA Frontend (`frontend/`)**: React 18 + TypeScript (`strict`) + Vite + Tailwind CSS served by FastAPI. Supports English (`en`) and Hindi (`hi`) via `react-i18next`, WCAG 2.2 AA (and 7:1 contrast **Severe Day Mode** + **Simple Reading Mode** via canonical `utils/theme.ts` tokens), data-table alternatives for charts, and offline service worker caching.

---

## 2. Repository File Tree

```text
Saans/
├── PLAN.md
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CHANGELOG.md
├── LICENSE
├── Makefile
├── Dockerfile
├── vercel.json
├── firestore.rules
├── pyproject.toml
├── package.json
├── .github/workflows/ci.yml
├── api/index.py
├── docs/
│   ├── quality-report.md
│   ├── quality-v2-review.md
│   ├── quality-v2-log.md
│   ├── threat-model.md
│   └── adr/
│       ├── 0001-deterministic-impact-engine.md
│       ├── 0002-caching-and-coalescing-strategy.md
│       ├── 0003-privacy-and-pii-minimization.md
│       └── 0004-graceful-fallback-and-demo-mode.md
├── backend/app/
│   ├── main.py
│   ├── config.py
│   ├── constants.py
│   ├── errors.py
│   ├── logging_config.py
│   ├── middleware.py
│   ├── dependencies.py
│   ├── api/v1/routes.py
│   ├── models/
│   │   ├── domain.py
│   │   └── api.py
│   └── services/
│       ├── air_service.py
│       ├── cache.py
│       ├── chat_responder.py
│       ├── community_service.py
│       ├── exposure_calculator.py
│       ├── gemini_prompts.py
│       ├── gemini_service.py
│       ├── grounding_validator.py
│       ├── http_client.py
│       ├── impact_engine.py
│       ├── plan_copy_hi.py
│       ├── plan_templates.py
│       ├── profile_repo.py
│       └── sample_data.py
├── frontend/src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── hooks/
│   │   ├── useSaansAlmanac.ts
│   │   ├── useLocationSearch.ts
│   │   └── useAskSaans.ts
│   ├── components/
│   │   ├── AirSnapshotCard.tsx
│   │   ├── AskSaansChat.tsx
│   │   ├── BreathingWindowStrip.tsx
│   │   ├── ChatLog.tsx
│   │   ├── CitySuggestionList.tsx
│   │   ├── CommunityBriefView.tsx
│   │   ├── CommunityResolutionsList.tsx
│   │   ├── DailyPlanView.tsx
│   │   ├── ErrorBoundary.tsx
│   │   ├── ForecastChart.tsx
│   │   ├── ForecastDataTable.tsx
│   │   ├── HazeToggle.tsx
│   │   ├── Header.tsx
│   │   ├── HeaderToolbar.tsx
│   │   ├── HouseholdProfileForm.tsx
│   │   ├── ImpactExplanationModal.tsx
│   │   ├── LocationSelector.tsx
│   │   ├── PlanImpactLedger.tsx
│   │   ├── ProfileFlagsFieldset.tsx
│   │   ├── ProfileFormFields.tsx
│   │   ├── SafetyBanner.tsx
│   │   ├── SnapshotMetricsGrid.tsx
│   │   └── TimelineActionRow.tsx
│   ├── services/
│   │   ├── apiClient.ts
│   │   └── storage.ts
│   ├── utils/
│   │   ├── aqiStyles.ts
│   │   └── theme.ts
│   ├── i18n/
│   │   ├── index.ts
│   │   ├── en.json
│   │   └── hi.json
│   └── __tests__/
│       ├── App.test.tsx
│       ├── a11y.test.tsx
│       ├── i18n.test.tsx
│       ├── offline.test.tsx
│       └── refactor-units.test.tsx
├── tests/
│   ├── conftest.py
│   ├── test_api_routes.py
│   ├── test_cache_and_resilience.py
│   ├── test_gemini_and_fallbacks.py
│   ├── test_impact_engine.py
│   ├── test_profile_and_firestore_rules.py
│   ├── test_security_and_validation.py
│   └── e2e/saans.spec.ts
└── evals/
    ├── scenarios.json
    └── run_evals.py
```

---

## 3. Core Engineering Specifications

- **Privacy & PII Minimization**: All coordinates are rounded to **2 decimal places** ($\approx 1.1\text{ km}$ grid resolution) at ingestion. Sensitive health vulnerabilities are captured as a single boolean flag (`has_sensitive_member: bool`). Profiles in Firestore (`saans_profiles/{uid}`) carry a 30-day TTL and are erasable via `DELETE /api/v1/profile`.
- **Deterministic Impact Engine**: Computes outdoor window shift reduction, fitted N95 filtration range ($65\%\text{–}85\%$), steady-state room HEPA/Corsi-Rosenthal filtration ($\text{ACH} = \text{CADR} / V$), window sealing infiltration reduction ($F_{\text{inf}}: 0.78 \rightarrow 0.34$), 24-hour time-weighted personal exposure, and weekly $\text{kg CO}_2$ & $\text{g PM}_{2.5}$ transport savings.
- **Security & Prompt-Injection Defense**: Pydantic v2 `extra="forbid"`, $32\text{ KB}$ body size cap, `<user_query>` XML delimiters, post-generation numeric claim verification (`validate_numeric_claims_in_text`), strict CSP (`default-src 'self'`), HSTS, and per-IP/UID token-bucket rate limiting.
