# Saans ("breath") — Breathe Smarter Through Smog Season

> **A production-grade, GenAI-powered & deterministically grounded assistant that helps families, schools, and communities navigate severe winter smog and urban air pollution.**

[![License: MIT](https://img.shields.io/badge/License-MIT-teal.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](pyproject.toml)
[![React 18 + TypeScript](https://img.shields.io/badge/Frontend-React_18_%2B_TS_Strict-0f766e.svg)](package.json)
[![WCAG 2.2 AA](https://img.shields.io/badge/Accessibility-WCAG_2.2_AA_%2F_jest--axe-emerald.svg)](frontend/src/__tests__/a11y.test.tsx)

---

## 1. Problem & Solution

### The Problem
Every winter across Northern and Eastern India (and urban centers globally), thermal inversions trap fine particulate matter ($\text{PM}_{2.5}$ and $\text{PM}_{10}$), pushing the National Air Quality Index (NAQI) into **Very Poor (301–400)** and **Severe (401+)** territory. Families face three daily challenges:
1. **Conflicting or vague advice**: Raw AQI numbers rarely answer *"Is it safe for my 3-year-old to go outside right now, and which 3 hours today have the lowest PM2.5?"*
2. **Myths vs. physics**: Households spend money on indoor plants or cloth masks that do not filter $\text{PM}_{2.5}$, while overlooking ₹0 high-impact habits (morning window-sealing, wet-mopping, afternoon cross-ventilation) or low-cost DIY box-fan filtration (Corsi-Rosenthal setups).
3. **Invisible impact**: Commuters and Resident Welfare Associations (RWAs) rarely see the concrete personal exposure reduction (%) or collective $\text{CO}_2$ and $\text{PM}_{2.5}$ emissions avoided by shifting daily routines.

### The Saans Solution
**Saans** combines a **pure Python deterministic Impact Engine** with **Google Gemini 2.5 Flash** (`google-genai` SDK) and **Google Air Quality API**:
- **3-Second Answer**: Immediately answers whether it is safe outside today, highlighting the **Best Outdoor Window** (afternoon solar dispersion, e.g., `13:00–16:00`) and **Worst Smog Peak** (morning thermal inversion, e.g., `06:00–10:00`) using **color + icon + text** (never color alone).
- **Location- & Lifestyle-Tailored Daily Plan**: Generates Morning, Commute, Daytime, Evening, and Night routines across **Low-Emission Routines**, **Indoor Air Hacks** (tiered by ₹0 / Low / Moderate budget, explicitly debunking the houseplant myth), and **Sustainable Alternatives**.
- **Deterministic Impact Engine (Zero LLM Math Hallucinations)**: Every percentage reduction, $\mu\text{g/m}^3$ exposure score, room CADR/ACH figure, and $\text{kg CO}_2$ transport calculation comes from cited physical formulas (`constants.py` + `impact_engine.py`) with an expandable **"How was this calculated?"** drawer and confidence label. A post-generation validator rejects any Gemini output containing ungrounded numbers.
- **Ask Saans (Streaming Grounded Q&A)**: Server-Sent Events (SSE) chat grounded in the user's live AQI and coarse profile, strictly scoped to air quality, health protection, and sustainability.
- **Community Mode**: Shareable, printable one-page **Neighborhood Action Brief** for RWAs and schools with an interactive $N$-household slider computing collective weekly $\text{CO}_2$ and $\text{PM}_{2.5}$ avoided.
- **Multilingual & WCAG 2.2 AA Accessible**: Full English (`en`) and Hindi (`hi`) support, 7:1 high-contrast **Severe Day Mode** (top 3 actions), **Simple Reading Mode**, accessible data-table toggle for charts, and offline PWA support.

---

## 2. Requirements Traceability Matrix

Every clause of the problem statement is mapped directly to its implementation and verification test:

| Problem Statement Requirement | Implementing Feature & UI Screen | Primary Source Files | Screenshot & Verification Tests |
| :--- | :--- | :--- | :--- |
| **"GenAI-powered assistant that helps families and communities navigate severe winter smog and urban air pollution"** | **Almanac Field Guide & Ask Saans Desk**: Grounded Gemini 2.5 Flash planner (`POST /api/v1/plan`), SSE Q&A (`POST /api/v1/chat`), and Neighbourhood Brief (`POST /api/v1/community-brief`) | [`backend/app/services/gemini_service.py`](backend/app/services/gemini_service.py), [`backend/app/api/v1/routes.py`](backend/app/api/v1/routes.py), [`frontend/src/App.tsx`](frontend/src/App.tsx) | [`docs/screenshots/after-1280.webp`](docs/screenshots/after-1280.webp), [`tests/test_api_routes.py`](tests/test_api_routes.py), [`tests/e2e/saans.spec.ts`](tests/e2e/saans.spec.ts) |
| **"Suggest low-emission daily routines"** | **Chapter III (Daily Almanac Timetable — Commute & Daytime Entries)**: Off-peak commute timing, mode shift (`car/two_wheeler → metro`), no-idling at red lights, WFH on Severe days | [`backend/app/services/impact_engine.py`](backend/app/services/impact_engine.py), [`backend/app/services/gemini_service.py`](backend/app/services/gemini_service.py), [`frontend/src/components/DailyPlanView.tsx`](frontend/src/components/DailyPlanView.tsx) | [`docs/screenshots/after-1280.webp`](docs/screenshots/after-1280.webp), [`tests/test_impact_engine.py`](tests/test_impact_engine.py), [`evals/run_evals.py`](evals/run_evals.py) |
| **"Indoor air quality hacks"** | **Chapter III (Morning & Night Entries + Filtration Sizing Column)**: Tiered by budget: **₹0** (window sealing during `06:00–10:00`, wet-mopping, no incense), **Low** (DIY box-fan + MERV13/HEPA filter, fitted N95), **Moderate** (room CADR sizing for 4.8 ACH + explicit indoor plant myth warning) | [`backend/app/services/impact_engine.py`](backend/app/services/impact_engine.py), [`frontend/src/components/DailyPlanView.tsx`](frontend/src/components/DailyPlanView.tsx) | [`docs/screenshots/after-768.webp`](docs/screenshots/after-768.webp), [`tests/test_impact_engine.py`](tests/test_impact_engine.py), [`frontend/src/__tests__/App.test.tsx`](frontend/src/__tests__/App.test.tsx) |
| **"Sustainable alternatives"** | **Chapter III (Evening Entry) & Chapter V (Neighbourhood Action Brief)**: Clean cooking transition (`biomass/lpg → induction` + exhaust), public transit & carpooling, RWA electric heaters for night guards instead of open leaf/wood burning | [`backend/app/constants.py`](backend/app/constants.py), [`backend/app/services/gemini_service.py`](backend/app/services/gemini_service.py), [`frontend/src/components/CommunityBriefView.tsx`](frontend/src/components/CommunityBriefView.tsx) | [`docs/screenshots/after-1920.webp`](docs/screenshots/after-1920.webp), [`tests/test_api_routes.py`](tests/test_api_routes.py), [`evals/run_evals.py`](evals/run_evals.py) |
| **"Tailored to the user's location and lifestyle"** | **Chapter I (Station & Coarse Grid) + Household & Commute Ledger**: Coarse 2-decimal location search/geolocation + 24h diurnal SVG breathing window strip + coarse household profile (size, children <5, elderly, sensitive flag, commute mode, room sq ft, fuel, budget, WFH) | [`backend/app/services/air_service.py`](backend/app/services/air_service.py), [`frontend/src/components/LocationSelector.tsx`](frontend/src/components/LocationSelector.tsx), [`frontend/src/components/HouseholdProfileForm.tsx`](frontend/src/components/HouseholdProfileForm.tsx) | [`docs/screenshots/after-320.webp`](docs/screenshots/after-320.webp), [`tests/test_cache_and_resilience.py`](tests/test_cache_and_resilience.py), [`evals/run_evals.py`](evals/run_evals.py) |
| **"Clearly explaining the direct impact of their choices"** | **Chapter II (Atmospheric Haze Toggle) & Chapter III (Measured Margin Impact Annotations)**: Deterministic before/after 24h $\text{PM}_{2.5}$ score, per-action reduction (%), weekly $\text{kg CO}_2$ & $\text{g PM}_{2.5}$ saved, labeled Berkeley Earth heuristic, and expandable *"How was this calculated?"* formula/assumptions/citation drawer | [`backend/app/services/impact_engine.py`](backend/app/services/impact_engine.py), [`frontend/src/components/ImpactExplanationModal.tsx`](frontend/src/components/ImpactExplanationModal.tsx) | [`docs/screenshots/after-1280.webp`](docs/screenshots/after-1280.webp), [`tests/test_impact_engine.py`](tests/test_impact_engine.py), [`tests/test_gemini_and_fallbacks.py`](tests/test_gemini_and_fallbacks.py) |

---

## 3. Architecture Diagram

```mermaid
flowchart TB
    subgraph Browser["React 18 + TypeScript + Tailwind PWA (EN / HI)"]
        Hero["1. Location & 2. Live Air Snapshot\n(Color + Icon + Text, Chart/Table Toggle)"]
        Form["3. Coarse Household Profile\n& Personalized Daily Plan"]
        Drawer["Expandable Impact Drawers\n(Formula, Assumptions, Confidence)"]
        Chat["4. Ask Saans (SSE Streaming Q&A)\n& 5. RWA/School Community Brief"]
        SW["Service Worker + localStorage\n(Offline Snapshot & Plan)"]
    end

    subgraph Backend["FastAPI Single-Container Backend (/api/v1)"]
        SecMW["Security Middleware\nCSP, HSTS, Token-Bucket Rate Limiter,\n32KB Cap, Request ID Scrubbing"]
        AirSvc["AirQualityService\n15m AsyncTTLCache + Request Coalescing\n+ Circuit Breaker"]
        ImpactEng["Deterministic Impact Engine\n(Pure Python + Cited Constants v2026.1.0)"]
        GemSvc["GeminiPlannerService (gemini-2.5-flash)\nStructured JSON Schema + Numeric Claim Validator\n+ Deterministic Fallback"]
        ProfRepo["ProfileRepository\nFirebase Auth Verification + 30d TTL\n+ Delete My Data"]
    end

    subgraph GCP["Google Cloud & Maps Platform"]
        G_AQ["Google Air Quality API"]
        G_Maps["Google Geocoding API"]
        G_Gem["Google Gemini API (google-genai)"]
        G_FS["Cloud Firestore + Firebase Auth"]
        G_SM["Secret Manager + Cloud Run + Cloud Logging"]
    end

    Hero & Form & Chat <-->|JSON / SSE| SecMW
    Browser <--> SW
    SecMW --> AirSvc & ImpactEng & GemSvc & ProfRepo
    ImpactEng -->|Immutable Ground Truth| GemSvc
    AirSvc -->|2-Decimal Lat/Lon| G_AQ & G_Maps
    GemSvc -->|response_schema / stream| G_Gem
    ProfRepo -->|profiles/uid| G_FS
    Backend -.-> G_SM
```

---

## 4. Quick Setup (< 5 Minutes)

Saans runs out-of-the-box in **Demo Mode** when API keys are omitted, and automatically activates live Google APIs when keys are provided in `.env`.

```bash
# 1. Install Python (3.12+) & Node (20+) dependencies
make setup

# 2. (Optional) Copy .env.example to .env and add your Google API keys
cp .env.example .env

# 3. Build frontend bundle and start the server at http://127.0.0.1:8080
npm run build
make dev
```

For dual hot-reload during frontend development:
```bash
# Terminal 1: FastAPI backend on port 8080
python -m uvicorn backend.app.main:app --reload --port 8080

# Terminal 2: Vite dev server on port 5173 (proxies /api to :8080)
npm run dev
```

---

## 5. Environment Variables & Google Services Usage

| Variable | Google Service | How It Is Used in Saans |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | **Google Gemini API (`google-genai` SDK)** | Server-side only. Powers `gemini-2.5-flash` structured JSON plan generation (`POST /api/v1/plan`) and streaming Q&A (`POST /api/v1/chat`) grounded in the Impact Engine payload. |
| `GOOGLE_AIR_QUALITY_API_KEY` | **Google Air Quality API** | Server-side only. Queries `currentConditions:lookup` with `LOCAL_AQI` (India NAQI), `POLLUTANT_CONCENTRATION` ($\text{PM}_{2.5}, \text{PM}_{10}$), and `HEALTH_RECOMMENDATIONS`. Cached for 15 minutes per $\approx 1.1\text{ km}$ grid cell. |
| `GOOGLE_MAPS_API_KEY` | **Google Geocoding API** | Server-side location autocomplete (`GET /api/v1/locations`), immediately rounding returned coordinates to 2 decimal places. If a browser Maps key is ever added, restrict it by HTTP referrer in Google Cloud Console. |
| `GCP_PROJECT_ID` / `FIRESTORE_COLLECTION` | **Cloud Firestore & Firebase Auth** | Stores coarse household profiles (`GET/PUT/DELETE /api/v1/profile`) keyed by verified Firebase Anonymous Auth UID with a 30-day TTL and enforced by [`firestore.rules`](firestore.rules). |
| `ENABLE_SECRET_MANAGER` | **Google Cloud Secret Manager** | When `true` on Cloud Run, [`backend/app/config.py`](backend/app/config.py) resolves `GEMINI_API_KEY`, `GOOGLE_AIR_QUALITY_API_KEY`, and `GOOGLE_MAPS_API_KEY` directly from `projects/<id>/secrets/<name>/versions/latest`. |
| `LOG_LEVEL` | **Google Cloud Logging** | [`backend/app/logging_config.py`](backend/app/logging_config.py) outputs Cloud Logging-compatible structured JSON with `severity`, `request_id`, and automatic PII scrubbing. |

---

## 6. Security & Privacy Model

- **Zero Secrets in Code**: All API keys are loaded server-side from environment variables or Secret Manager.
- **Coordinate Rounding (2 Decimal Places)**: Browser geolocation runs **only on explicit user click** and coordinates are truncated to 2 decimals ($\approx 1.1\text{ km}$) at both client and Pydantic model boundaries ([`backend/app/models/domain.py`](backend/app/models/domain.py)).
- **Coarse Household Categories & No Medical PII**: Health sensitivity is a single coarse boolean flag (`has_sensitive_member`), never stored by medical condition name. Request bodies and health flags are never logged.
- **User Data Ownership & Erasure**: Profiles carry a 30-day TTL (`expires_at_iso`). Clicking **"Delete my data"** in the header calls `DELETE /api/v1/profile` and clears `localStorage`.
- **Prompt-Injection & Numeric Hallucination Defense**: User questions are sanitized of HTML tags, checked against domain scope and medical-dosage guardrails, and wrapped in `<user_query>` XML delimiters. Every numeric claim in Gemini's output is verified against `extract_allowed_numbers()` before reaching the user.
- **Hardened HTTP Surface**: Strict CSP (`default-src 'self'`, `frame-ancestors 'none'`), HSTS, `X-Content-Type-Options: nosniff`, `Permissions-Policy: geolocation=(self)`, locked-down CORS, $32\text{ KB}$ body size cap, and per-IP + per-UID token-bucket rate limiting.

---

## 7. Accessibility Statement (WCAG 2.2 AA)

Saans is engineered and tested to meet **WCAG 2.2 Level AA** (and 7:1 AAA contrast in Severe Day Mode):
- **Semantic Structure & Keyboard Navigation**: Skip-to-content link, `<header>`, `<nav>`, `<main>`, `<section>`, `<footer>` landmarks, logical heading hierarchy (`h1` → `h4`), and high-visibility `:focus-visible` outlines.
- **Non-Color Sensory Cues**: Every AQI category pairs high-contrast color with a distinct geometric symbol (`●`, `◆`, `■`, `▲`, `⬢`, `✖`), category name, and numeric AQI.
- **Chart Accessibility**: The 24-hour forecast chart includes a descriptive `aria-label` summary and a one-click **"Show Accessible Data Table"** toggle (`<table>` with `<th scope="col/row">`).
- **Cognitive & Low-Vision Modes**: **Severe Day Mode** switches to a 7:1 yellow-on-obsidian palette showing only the Top 3 priority actions; **Simple Reading Mode** condenses action cards to core steps.
- **Touch & Motion**: All interactive controls meet the $\ge 44\times 44\text{ px}$ touch target minimum and respect `prefers-reduced-motion`.

---

## 8. Testing & Evaluation Commands

```bash
# Run all linters & typecheckers (ruff, mypy --strict, eslint, tsc --noEmit, prettier)
make lint

# Run backend pytest + hypothesis property tests, frontend vitest + jest-axe, and 16 golden evals
make test

# Run the 16 golden evaluation scenarios standalone
make eval

# Run Playwright E2E + automated @axe-core/playwright accessibility scan (desktop & mobile)
npm run test:e2e

# Run dependency vulnerability audits
make audit
```

---

## 9. Deployment to Google Cloud Run

```bash
# Build and test the multi-stage non-root Docker container locally
docker build -t saans-app:latest .
docker run --rm -p 8080:8080 saans-app:latest

# Deploy to Google Cloud Run (asia-south1) with Secret Manager integration
make deploy GCP_PROJECT_ID=your-gcp-project-id GCP_REGION=asia-south1
```

---

## 10. Honest Limitations & Disclaimers

1. **General Wellness Guidance Only (Not Medical Advice)**: Saans provides environmental exposure-reduction and sustainability guidance. It never diagnoses medical conditions or recommends medications or dosages. Users with asthma, COPD, or cardiovascular disease should follow their clinician's action plan and seek emergency care (`112` / `108`) if red-flag symptoms appear.
2. **Microenvironment Model Assumptions**: The deterministic Impact Engine uses peer-reviewed residential infiltration ($F_{\text{inf}}$) and real-world N95 fit-loss ($65\%\text{–}85\%$) constants. Actual indoor $\text{PM}_{2.5}$ depends on building age, window frame construction, and local point sources; therefore, Saans displays confidence bands and percentage ranges rather than false single-point precision.
3. **Cigarette-Equivalence Framing**: The Berkeley Earth comparison ($\approx 22\ \mu\text{g/m}^3\ \text{PM}_{2.5} \approx 1\text{ cigarette/day}$) is clearly labeled in the UI as a rough, contested communication heuristic (`confidence: low`), never medical fact.
