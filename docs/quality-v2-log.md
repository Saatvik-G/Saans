# Saans ("breath") — Code Quality V2 Audit & Execution Log (`89 → 96+`)

> **Started**: 2026-11-29T18:00:00+05:30
> **Protected Baselines (Must Not Regress)**: Security (99), Efficiency (100), Testing (99), Accessibility (100), Problem Alignment (100).
> **Golden 16-Scenario Impact Engine SHA-256 Fingerprint (Immutable)**:
> `0eb9df25c3fa314487a08e3a8d94aabf83ce3d4fd5f997605f0de68dbf7c4b9b`

---

## STEP 0: CONFIRM WHAT IS BEING JUDGED

### 0.1 Git Log (`git log --oneline -20`) & Clean Working Tree (`git status`)

```text
0ba4fef docs(repo): add CONTRIBUTING.md, Makefile help target, and final quality report metrics
a610efb refactor(frontend): shared theme tokens, data hooks, and sub-components for oversized views
ebfad62 refactor(frontend): extract useSaansAlmanac hook, ErrorBoundary and focused sub-components
28431bb refactor(backend): tighten Firestore protocols, simplify commute rule, type evals
5ae5ab2 refactor(gemini): split gemini_service into plan_templates, chat_responder, and community_service
06e0334 refactor(impact-engine): extract exposure_calculator module keeping every function <=40 lines and byte-identical outputs
baef3f2 refactor(services): flatten air_service, sample_data, profile_repo, and main with zero Any
3554e46 refactor(core): add centralized SaansError hierarchy and remove Any/type-ignore in core modules
3efb22f feat(almanac): redesign UI as Air-Quality Field Guide Almanac and complete security/a11y/mutation audit
abe60a9 fix(vercel): pin Python 3.12 and pydantic>=2.12 prebuilt wheels for Vercel uv builder
6a57d47 chore(deploy): add zero-config Vercel serverless & static deployment support
e381be4 feat: build production-grade Saans urban smog & low-emission assistant
--- GIT STATUS ---
(clean working tree, 0 modified/untracked files)
```

### 0.2 Repository File Count, Total Size, and Top 40 Files by Line Count

```text
Total tracked/source files: 136 | Total size: 1242.1 KB (1.21 MB)
  9385 lines |   322051 B | package-lock.json
   378 lines |    27190 B | backend/app/services/plan_templates.py
   370 lines |    11739 B | evals/scenarios.json
   369 lines |    14936 B | backend/app/services/gemini_service.py
   346 lines |    15786 B | backend/app/services/chat_responder.py
   346 lines |    15344 B | backend/app/services/impact_engine.py
   318 lines |    11167 B | frontend/src/__tests__/mockData.ts
   276 lines |    10681 B | backend/app/services/air_service.py
   273 lines |     8029 B | backend/app/models/domain.py
   271 lines |    11249 B | tests/test_gemini_and_fallbacks.py
   241 lines |     9347 B | backend/app/services/profile_repo.py
   238 lines |     7230 B | backend/app/services/sample_data.py
   219 lines |    14055 B | PLAN.md
   216 lines |     5533 B | frontend/src/types/openapi.d.ts
   208 lines |    12398 B | backend/app/services/community_service.py
   197 lines |     8061 B | backend/app/services/exposure_calculator.py
   189 lines |    16514 B | docs/audit-log.md
   188 lines |     7291 B | tests/test_profile_and_firestore_rules.py
   186 lines |    16885 B | README.md
   186 lines |     5474 B | frontend/src/hooks/useSaansAlmanac.ts
   178 lines |     5014 B | frontend/src/services/apiClient.ts
   177 lines |     6960 B | backend/app/api/v1/routes.py
   173 lines |     5360 B | frontend/src/components/BreathingWindowStrip.tsx
   169 lines |     6767 B | tests/test_impact_engine.py
   167 lines |     5702 B | frontend/src/components/HouseholdProfileForm.tsx
   166 lines |     4557 B | backend/app/models/api.py
   163 lines |    12303 B | docs/quality-refactor-log.md
   160 lines |     5292 B | tests/test_cache_and_resilience.py
   150 lines |     4948 B | frontend/src/components/CommunityBriefView.tsx
   142 lines |     5588 B | frontend/src/components/PlanImpactLedger.tsx
   140 lines |    11107 B | frontend/src/i18n/hi.json
   140 lines |     6478 B | frontend/src/i18n/en.json
   138 lines |     4751 B | frontend/src/components/Header.tsx
   137 lines |     5315 B | frontend/src/App.tsx
   136 lines |     4810 B | frontend/src/components/LocationSelector.tsx
   128 lines |     4691 B | tests/test_api_routes.py
   127 lines |     5109 B | evals/run_evals.py
   123 lines |     3778 B | frontend/src/components/AskSaansChat.tsx
   122 lines |     5599 B | backend/app/constants.py
   121 lines |     4535 B | frontend/src/components/AirSnapshotCard.tsx
```

**Why Code Quality stayed at 89**:
1. Look at the top 7 Python files above: **`plan_templates.py` (378 lines), `gemini_service.py` (369 lines), `chat_responder.py` (346 lines), `impact_engine.py` (346 lines), `air_service.py` (276 lines), `domain.py` (273 lines), `test_gemini_and_fallbacks.py` (271 lines)** are **all still over 250 lines**!
2. Even after creating `frontend/src/utils/theme.ts`, **half the frontend components** (`App.tsx`, `Header.tsx`, `HeaderToolbar.tsx`, `SafetyBanner.tsx`, `DailyPlanView.tsx`, `PlanImpactLedger.tsx`, `TimelineActionRow.tsx`, `ImpactExplanationModal.tsx`) **never adopted `themed()`** — creating glaring inconsistency across the frontend!
3. **`middleware.py`** constructs raw `JSONResponse(status_code=413/429)` instead of using the error model in `errors.py`.
4. **`air_service.py` and `sample_data.py`** duplicate the exact same `_build_window_summary` / `_summarize_window` helper and hardcode `"13:00"`, `"16:00"`, `"06:00"`, `"10:00"`, `[13:16]`, `[6:10]`.
5. **`impact_engine.py:246`** has dead dummy code `_wfh_eligible = can_work_from_home` and **`exposure_calculator.py:1` docstring** still contains meta-refactor commentary (`"Extracted from impact_engine.py to keep every module < 240 lines..."`).
6. **`README.md` and `PLAN.md`** have stale file trees that don't mention any of the refactored modules (`exposure_calculator.py`, `plan_templates.py`, `chat_responder.py`, `community_service.py`, `useSaansAlmanac.ts`, `theme.ts`).

### 0.3 Baseline Verification (`make lint test eval build`)
- `python -m ruff check backend tests evals` → `All checks passed!`
- `python -m mypy backend tests evals` → `Success: no issues found in 37 source files`
- `npm run lint && npm run typecheck && npm run format:check` → `0 errors, 0 warnings`
- `python -m pytest` → `37 passed (TOTAL 1434 stmts, 56 miss, 96% coverage)`
- `npm test` → `Test Files 5 passed (5) | Tests 11 passed (11)`
- `python -m evals.run_evals` → `16/16 scenarios passed (100% required)`
- `npm run build` → `dist/assets/index-Cl-RniJX.css 25.22 kB (gzip 5.10 kB)`, `dist/assets/index-d4z40xFr.js 68.41 kB (gzip 21.65 kB)`, `dist/assets/vendor-RJld4pNK.js 189.79 kB (gzip 61.23 kB)`


---

## STEP 1 & STEP 2: REVIEWER AUDIT & LOWEST-SCORER FIXES

Full per-file review and before/after score table saved to [`docs/quality-v2-review.md`](quality-v2-review.md).

### Summary of Concrete Code-Quality Fixes Applied:
1. **`plan_templates.py` (378 $\rightarrow$ 248 lines) + `plan_copy_hi.py` (184 lines)**:
   - Extracted Hindi action templates into `backend/app/services/plan_copy_hi.py`.
   - Replaced magic clinical AQI threshold numbers (`301`, `201`, `250`) with named constants (`AQI_VERY_POOR_THRESHOLD`, `AQI_SENSITIVE_ALERT_THRESHOLD`, `AQI_CHILD_ALERT_THRESHOLD`).
   - Split 76-line daytime-to-night functions into `< 35`-line functions.
2. **`chat_responder.py` (346 $\rightarrow$ 167 lines) + `grounding_validator.py` (230 lines)**:
   - Extracted HTML sanitization (`sanitize_text`), domain scope / prompt-injection guardrails (`is_query_in_scope`), and numeric grounding verification (`extract_allowed_numbers`, `validate_numeric_claims_in_text`, `NUMERIC_CLAIM_TOLERANCE = 0.51`) into `backend/app/services/grounding_validator.py`.
   - Replaced hardcoded `0.092903 * 2.9 * 4.8` in `chat_responder.py` with `SQFT_TO_SQM * DEFAULT_ROOM_HEIGHT_M * TARGET_ROOM_ACH` imported from `constants.py`.
3. **`gemini_service.py` (369 $\rightarrow$ 248 lines) + `gemini_prompts.py` (150 lines)**:
   - Extracted Pydantic structured-output schemas (`_LLMGeneratedAction`, `_LLMGeneratedPlanPayload`), XML prompt serializers, and ground-truth merger into `backend/app/services/gemini_prompts.py`.
   - Removed leaky `build_community_action_brief` re-export and updated `routes.py` to import directly from `backend.app.services.community_service`.
   - Extracted `_invoke_gemini_sdk` and `_resolve_plan_with_retries`.
4. **`impact_engine.py` (346 $\rightarrow$ 248 lines) & `exposure_calculator.py` (239 lines)**:
   - Removed dead variable `_wfh_eligible = can_work_from_home`.
   - Replaced meta-refactor docstring in `exposure_calculator.py`.
   - Extracted `_bounded_range()`, `_compute_emission_deltas()`, and `_compute_baseline_24h_dose()`, and named all physical/time-budget constants (`MIN_ROOM_AREA_SQFT`, `MAX_ROOM_AREA_SQFT`, `MAX_CADR_M3H`, `TARGET_ROOM_ACH`, `HOURS_PER_DAY`, `SLEEP_HOURS`, `COOKING_ACTIVE_HOURS`, `DEFAULT_COMMUTE_HOURS`, `WFH_COMMUTE_HOURS`, `DEFAULT_OUTDOOR_HOURS`).
5. **`air_service.py` (276 $\rightarrow$ 241 lines) & `sample_data.py` (237 lines)**:
   - Removed dead constant `GOOGLE_AQ_FORECAST_URL`.
   - Unified duplicate window averaging functions into a single canonical `summarize_time_window()` and shared `BEST_WINDOW_HOURS` / `WORST_WINDOW_HOURS` constants in `sample_data.py`.
   - Extracted `_build_live_snapshot()` so `_fetch_google_air_quality()` is 19 lines.
6. **`errors.py`, `middleware.py`, `profile_repo.py` (248 lines), `domain.py` (247 lines), `main.py` (121 lines), `routes.py` (180 lines)**:
   - Added `PayloadTooLargeError` (413), `RateLimitExceededError` (429), and `to_error_response()` to `errors.py` and used them in `middleware.py`; added public `configure_capacity()` on `TokenBucketRateLimiter`; removed unused logger.
   - Deduplicated `_validate_safe_city_name()` in `domain.py`.
   - Extracted `_build_record()` and `_try_save_firestore_profile()` in `profile_repo.py`.
   - Extracted `_snapshot_for_location()` in `routes.py` and `_configure_middleware()` + `candidate.is_relative_to(dist_dir)` in `main.py`.
7. **Frontend Unification (`utils/theme.ts`, `apiClient.ts` 178 $\rightarrow$ 152 lines, `useSaansAlmanac.ts`)**:
   - Migrated all remaining components (`App.tsx`, `Header.tsx`, `HeaderToolbar.tsx`, `SafetyBanner.tsx`, `DailyPlanView.tsx`, `PlanImpactLedger.tsx`, `TimelineActionRow.tsx`, `ForecastDataTable.tsx`, `ImpactExplanationModal.tsx`) to use `themed()` from `utils/theme.ts`.
   - Refactored `apiClient.ts` around `requestJson<T>()`, `toCoarseLocation()`, and `parseSseDataLine()`.
   - Eliminated `eslint-disable-next-line react-hooks/exhaustive-deps` in `useSaansAlmanac.ts`.

---

## STEP 3: PROPORTIONAL & SKIM-FRIENDLY REPOSITORY

- Deleted redundant historical logs (`docs/audit-log.md`, `docs/quality-refactor-log.md`, `docs/submission-checklist.md`) and pre-redesign screenshots (`docs/screenshots/before-1280.webp`, `docs/screenshots/before-320.webp`).
- Rewrote [`README.md`](../README.md) (129 lines) to open with what Saans is, a 3-command Demo Mode quickstart, and an accurate 1:1 code map matching the real directory tree.
- Updated [`PLAN.md`](../PLAN.md) file tree to match all current backend and frontend modules.
- Confirmed every Python package `__init__.py` has a concise one-line module docstring.

---

## STEP 3.5: GITHUB REPOSITORY HYGIENE (Branch Protection Ruleset & Least-Privilege CI)

### 3.5.1 `gh auth status` & Repository Permissions
```text
$ gh auth status
github.com
  ✓ Logged in to github.com account Saatvik-G (keyring)
  - Active account: true
  - Git operations protocol: https
  - Token: gho_************************************
  - Token scopes: 'gist', 'read:org', 'repo', 'workflow'

$ gh api repos/Saatvik-G/Saans --jq '.permissions'
{"admin":true,"maintain":true,"pull":true,"push":true,"triage":true}
```

### 3.5.2 Create & Verify `protect-main` Branch Ruleset (Blocks Deletion & Force-Pushes, Allows Direct Fast-Forward Pushes)
```text
$ '{"name":"protect-main","target":"branch","enforcement":"active","conditions":{"ref_name":{"include":["~DEFAULT_BRANCH"],"exclude":[]}},"rules":[{"type":"deletion"},{"type":"non_fast_forward"}]}' | gh api -X POST repos/Saatvik-G/Saans/rulesets --input -
{"id":28336266,"name":"protect-main","target":"branch","source_type":"Repository","source":"Saatvik-G/Saans","enforcement":"active","conditions":{"ref_name":{"exclude":[],"include":["~DEFAULT_BRANCH"]}},"rules":[{"type":"deletion"},{"type":"non_fast_forward"}],"node_id":"RRS_lACqUmVwb3NpdG9yec5X_sq7zgGwYIo","created_at":"2026-11-29T18:35:31.519+05:30","updated_at":"2026-11-29T18:35:31.536+05:30"}

$ gh api repos/Saatvik-G/Saans/rulesets
[{"id":28336266,"name":"protect-main","target":"branch","source_type":"Repository","source":"Saatvik-G/Saans","enforcement":"active","node_id":"RRS_lACqUmVwb3NpdG9yec5X_sq7zgGwYIo","_links":{"self":{"href":"https://api.github.com/repos/Saatvik-G/Saans/rulesets/28336266"},"html":{"href":"https://github.com/Saatvik-G/Saans/rules/28336266"}}}]
```

### 3.5.3 CI Workflow Top-Level Least-Privilege Permissions (`.github/workflows/ci.yml`)
Confirmed top-level `permissions: contents: read` on lines 9–10 of `.github/workflows/ci.yml` and updated `pip-audit -r requirements.txt`.

---

## STEP 4: RE-GRADE & FULL VERIFICATION OUTPUTS

### 4.1 All Source Files Under 250 Lines
```text
  248 lines | backend/app/services/profile_repo.py
  248 lines | backend/app/services/plan_templates.py
  248 lines | backend/app/services/impact_engine.py
  248 lines | backend/app/services/gemini_service.py
  247 lines | backend/app/models/domain.py
  241 lines | backend/app/services/air_service.py
  239 lines | backend/app/services/exposure_calculator.py
  237 lines | backend/app/services/sample_data.py
  233 lines | tests/test_gemini_and_fallbacks.py
  230 lines | backend/app/services/grounding_validator.py
  208 lines | backend/app/services/community_service.py
  191 lines | frontend/src/hooks/useSaansAlmanac.ts
  188 lines | tests/test_profile_and_firestore_rules.py
  184 lines | backend/app/services/plan_copy_hi.py
  180 lines | backend/app/api/v1/routes.py
```

### 4.2 Full Linter, Test, Coverage, Eval, Bundle, Fingerprint & Security Audit Output
```text
$ python -m ruff check backend tests evals
All checks passed!

$ python -m mypy --strict backend tests evals
Success: no issues found in 40 source files

$ npm run lint && npm run typecheck && npm run format:check
> eslint "frontend/src/**/*.{ts,tsx}" --max-warnings 0
> tsc --noEmit
> prettier --check "frontend/src/**/*.{ts,tsx,json,css}"
All matched files use Prettier code style!

$ python -m pytest -q
.....................................                                    [100%]
TOTAL                                          1456     55    96%
(impact_engine.py: 100%, exposure_calculator.py: 100%, grounding_validator.py: 100%, chat_responder.py: 100%, routes.py: 100%, domain.py: 100%)

$ npm test
 ✓ src/__tests__/refactor-units.test.tsx (4 tests)
 ✓ src/__tests__/offline.test.tsx (1 test)
 ✓ src/__tests__/i18n.test.tsx (1 test)
 ✓ src/__tests__/App.test.tsx (4 tests)
 ✓ src/__tests__/a11y.test.tsx (1 test)
 Test Files  5 passed (5) | Tests  11 passed (11) (0 jest-axe violations)

$ python -m evals.run_evals
Eval Summary: 16/16 scenarios passed (100% required).

$ Golden 16-Scenario Impact Engine SHA-256 Fingerprint Check:
model_dump_json lines: 0eb9df25c3fa314487a08e3a8d94aabf83ce3d4fd5f997605f0de68dbf7c4b9b (IDENTICAL)

$ npm run build
dist/index.html                   0.97 kB │ gzip:  0.53 kB
dist/assets/index-Cl-RniJX.css   25.22 kB │ gzip:  5.10 kB
dist/assets/index-DNuBw9tu.js    68.50 kB │ gzip: 21.82 kB
dist/assets/vendor-RJld4pNK.js  189.79 kB │ gzip: 61.23 kB
✓ built in 1.48s

$ python -m pip_audit -r requirements.txt && npm audit --omit=dev
No known vulnerabilities found
found 0 vulnerabilities

$ Fresh-clone README smoke check:
Fresh-clone README smoke check PASSED: /healthz=200, /=200 (SPA HTML), /api/v1/plan=200 (actions=6)
```
