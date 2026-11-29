# Saans ("breath") — Code Quality Refactoring Log (`89 → 96+`)

> **Started**: 2026-11-29T14:16:07+05:30
> **Protected Baselines (Must Not Regress)**: Security (99), Efficiency (100), Testing (99), Accessibility (100), Problem Alignment (100).
> **Golden 16-Scenario Impact Engine SHA-256 Fingerprint (Immutable)**:
> `0eb9df25c3fa314487a08e3a8d94aabf83ce3d4fd5f997605f0de68dbf7c4b9b`

---

## STEP 0: SAFETY NET & BASELINE VERIFICATION

### 0.1 Baseline Command Outputs
- **Linters & Typecheckers**:
  - `python -m ruff check backend tests evals` → `All checks passed!`
  - `python -m mypy --strict backend tests evals` → `Success: no issues found in 32 source files`
  - `npm run lint && npm run typecheck && npm run format:check` → `0 errors, 0 warnings`
- **Test Suites & Coverage**:
  - `python -m pytest` → `37 passed in 5.02s` (Overall coverage: **96%**, `impact_engine.py`: **98%**, Mutation kill rate: **8/8 = 100.0%**)
  - `npm test` → `4 passed (4) | 7 passed (7)` (`jest-axe`: 0 violations)
  - `python -m evals.run_evals` → `16/16 scenarios passed (100% required)`
  - `npm run test:e2e` → `2 passed (17.0s)` (`desktop-chromium` + `mobile-chromium`, Light/Dark/Severe/Hindi/200% zoom, 0 axe violations)
- **Production Bundle Baseline (`npm run build`)**:
  - `dist/index.html`: `0.97 kB` (gzip: `0.54 kB`)
  - `dist/assets/index.css`: `26.01 kB` (gzip: `5.25 kB`)
  - `dist/assets/index.js`: `70.44 kB` (gzip: `20.45 kB`)
  - `dist/assets/vendor.js`: `189.79 kB` (gzip: `61.23 kB`)
  - **Total Initial Gzipped JS**: **81.68 kB**

---

## STEP 1: OBJECTIVE STATIC MEASUREMENT HIT LIST

### 1.1 Baseline Measurements (`measure_quality.py`)
1. **Top 10 Largest Files**:
   - `1189 lines` | `backend/app/services/gemini_service.py` (**> 300 lines**)
   - `541 lines` | `backend/app/services/impact_engine.py` (**> 300 lines**)
   - `318 lines` | `frontend/src/__tests__/mockData.ts`
   - `313 lines` | `frontend/src/components/DailyPlanView.tsx` (**> 300 lines & React > 150 lines**)
   - `304 lines` | `frontend/src/components/HouseholdProfileForm.tsx` (**> 300 lines & React > 150 lines**)
   - `295 lines` | `frontend/src/App.tsx` (**React > 150 lines**)
   - `290 lines` | `frontend/src/components/ForecastChart.tsx` (**React > 150 lines**)
   - `289 lines` | `frontend/src/components/AirSnapshotCard.tsx` (**React > 150 lines**)
   - `273 lines` | `backend/app/models/domain.py`
   - `271 lines` | `tests/test_gemini_and_fallbacks.py`
2. **React Components > 150 Lines (9 components)**:
   - `DailyPlanView.tsx` (313), `HouseholdProfileForm.tsx` (304), `App.tsx` (295), `ForecastChart.tsx` (290), `AirSnapshotCard.tsx` (289), `Header.tsx` (252), `LocationSelector.tsx` (239), `AskSaansChat.tsx` (204), `CommunityBriefView.tsx` (191).
3. **Production Python Functions > 40 Lines or Cyclomatic Complexity (CC) > 8**:
   - `build_deterministic_plan` (311 lines, CC=4 in `gemini_service.py`)
   - `compute_personal_exposure_summary` (197 lines, CC=14 in `impact_engine.py`)
   - `build_community_action_brief` (146 lines, CC=4 in `gemini_service.py`)
   - `_call_gemini_structured_plan` (132 lines, CC=12 in `gemini_service.py`)
   - `_fetch_google_air_quality` (112 lines, CC=17 in `air_service.py`)
   - `_build_grounded_deterministic_answer` (82 lines, CC=14 in `gemini_service.py`)
   - `create_app` (82 lines, CC=11 in `main.py`)
   - `extract_allowed_numbers` (76 lines, CC=2 in `gemini_service.py`)
   - `build_demo_snapshot` (66 lines, CC=8 in `sample_data.py`)
   - `compute_transport_emission_impact` (58 lines, CC=9 in `impact_engine.py`)
   - `compute_room_filtration_impact` (56 lines, CC=3 in `impact_engine.py`)
   - `get_profile` (54 lines, CC=10 in `profile_repo.py`)
   - `search_locations` (52 lines, CC=15 in `air_service.py`)
   - `generate_personalized_plan` (50 lines, CC=6 in `gemini_service.py`)
   - `_stream_from_gemini` (49 lines, CC=6 in `gemini_service.py`)
   - `save_profile` (43 lines, CC=4 in `profile_repo.py`)
   - `request_json` (41 lines, CC=6 in `http_client.py`)
   - `compute_clean_cooking_impact` (41 lines, CC=3 in `impact_engine.py`)
   - `verify_firebase_or_demo_uid` (37 lines, CC=12 in `profile_repo.py`)
   - `resolve_closest_demo_city` (21 lines, CC=12 in `sample_data.py`)
   - `resolve_secrets` (16 lines, CC=9 in `config.py`)
4. **Type Escape Hatches**:
   - `Any` / `as any` / `as never` occurrences: **19**
   - `# type: ignore` occurrences: **1**

### 1.2 Ranked Refactoring Plan (Step 2 Sequence)
1. **Commit 1 — Error Model & Type Purity (`backend/app/errors.py`, `middleware.py`, `config.py`, `logging_config.py`, `cache.py`, `http_client.py`)**:
   - Introduce a single, centralized `SaansError` exception hierarchy (`AuthenticationError`, `UpstreamServiceError`, `RateLimitExceededError`, `PayloadTooLargeError`) mapped to HTTP responses in one FastAPI exception handler.
   - Eliminate all `Any` and `# type: ignore` across backend and frontend using `typing.Protocol` and recursive JSON type aliases (`JsonValue`).
   - Simplify `config.resolve_secrets()` and `http_client.request_json()` so every function is $\le 40$ lines and $\text{CC} \le 6$.
2. **Commit 2 — Decompose `impact_engine.py` (541 → <240 lines per module, max function $\le 40$ lines, max $\text{CC} \le 6$)**:
   - Extract `backend/app/services/exposure_calculator.py` for 24-hour microenvironment time-weighted exposure, transport commute metric assembly, and cigarette heuristic calculation.
   - Keep `backend/app/services/impact_engine.py` as the clean public façade re-exporting all deterministic impact functions so existing imports and tests work unchanged and the 16-scenario SHA-256 fingerprint remains identical.
3. **Commit 3 — Decompose `gemini_service.py` (1189 → 4 focused modules, each <240 lines, max function $\le 40$ lines, max $\text{CC} \le 6$)**:
   - `backend/app/services/plan_templates.py`: Localized English & Hindi deterministic daily plan and emergency guidance builders (`build_deterministic_plan`, `build_emergency_guidance_card`).
   - `backend/app/services/community_service.py`: Neighborhood Action Brief builder (`build_community_action_brief`).
   - `backend/app/services/chat_responder.py`: Scope/prompt-injection guardrails, numeric grounding validator (`validate_numeric_claims_in_text`, `extract_allowed_numbers`), and deterministic Q&A responder.
   - `backend/app/services/gemini_service.py`: Lean `GeminiPlannerService` orchestrating `google-genai` (`gemini-2.5-flash`) structured output and SSE streaming while re-exporting public symbols for backward compatibility.
4. **Commit 4 — Flatten `air_service.py`, `sample_data.py`, `profile_repo.py`, and `main.py` (all functions $\le 40$ lines, max $\text{CC} \le 6$)**:
   - Extract response parsing helpers in `air_service.py` (`_parse_geocode_suggestion`, `_parse_aq_index_and_pollutants`, `_scale_hourly_curve`).
   - Replace nested `if` chains in `sample_data.py::resolve_closest_demo_city` with a declarative alias lookup dictionary.
   - Split Firestore vs. in-memory operations in `profile_repo.py` into single-purpose private methods with zero `Any`.
   - Extract SPA static route registration in `main.py`.
5. **Commit 5 — Frontend Hook & Sub-Component Decomposition (All `.tsx` components $\le 150$ lines, Error Boundary, Zero `as never`)**:
   - Extract `frontend/src/hooks/useSaansAlmanac.ts` (all data fetching, state, dark/severe/simple mode toggles, and profile persistence out of `App.tsx`).
   - Add `frontend/src/components/ErrorBoundary.tsx` wrapping the application.
   - Split oversized components into focused sub-components (`HeaderToolbar.tsx`, `ForecastDataTable.tsx`, `PlanImpactLedger.tsx`, `TimelineActionRow.tsx`, `ProfileFlagsFieldset.tsx`, `themeStyles.ts`), bringing every `.tsx` file under 150 lines.
6. **Commit 6 — Repo Hygiene (`CONTRIBUTING.md`, `Makefile` `make help`, updated `docs/quality-report.md` & `README.md`)**.
