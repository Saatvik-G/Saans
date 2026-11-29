# Saans ("breath") — Quality, Accessibility, Performance & Security Report

> **Date**: 2026-11-29
> **Version**: 1.0.0
> **Status**: ALL ACCEPTANCE GATES PASSED

---

## 1. Automated Verification Summary

| Gate | Target | Actual Result | Status |
| :--- | :--- | :--- | :--- |
| **Backend Linter (`ruff check`)** | 0 errors | `All checks passed!` (37 files) | ✅ PASS |
| **Backend Typecheck (`mypy --strict`)** | 0 errors | `Success: no issues found in 37 source files` | ✅ PASS |
| **Backend Line Coverage (`pytest --cov`)** | $\ge 90\%$ overall | **96% overall** (37 passed) | ✅ PASS |
| **Impact Engine Coverage (`impact_engine.py` + `exposure_calculator.py`)** | $\ge 98\%$ + Hypothesis property tests | **100% / 98% line coverage** + monotonicity & $[0,100]\%$ bounds verified | ✅ PASS |
| **Frontend Linters (`eslint`, `tsc --noEmit`, `prettier`)** | 0 errors, 0 warnings | 0 errors, 0 warnings (`All matched files use Prettier code style!`) | ✅ PASS |
| **Frontend Unit & `jest-axe` A11y (`vitest`)** | 100% pass, 0 axe violations | **5 test suites, 11 tests passed, 0 axe violations** | ✅ PASS |
| **Golden Scenario Evals (`make eval`)** | $\ge 15$ scenarios, 100% pass | **16/16 scenarios passed (100%)** across EN & HI | ✅ PASS |
| **E2E + Playwright Axe Scan (`npm run test:e2e`)** | Desktop + Mobile, EN + HI, 0 violations | **2/2 passed** (`desktop-chromium` 1280x800, `mobile-chromium` Pixel 7 390x844), **0 axe violations** | ✅ PASS |
| **Security Dependency Audit (`pip-audit` & `npm audit`)** | 0 production vulnerabilities | `pip-audit`: `No known vulnerabilities found`; `npm audit --omit=dev`: `found 0 vulnerabilities` | ✅ PASS |
| **Code Quality Architecture Gate** | Single-purpose modules, 0 `Any` / `# type: ignore`, React components $\le 150$ lines | Centralized `SaansError` hierarchy, decomposed backend services (`plan_templates`, `chat_responder`, `community_service`, `exposure_calculator`), extracted frontend hooks (`useSaansAlmanac`, `useLocationSearch`, `useAskSaans`) & sub-components | ✅ PASS |

---

## 2. Accessibility Audit Results (`jest-axe` & `@axe-core/playwright`)

### 2.1 Automated WCAG 2.2 AA Scans
- **Component-Level Scan (`frontend/src/__tests__/a11y.test.tsx`)**:
  - Engine: `jest-axe` v9.0.0 (`axe-core`)
  - Scope: Full rendered DOM tree including `<Header>`, `<SafetyBanner>`, `<LocationSelector>`, `<AirSnapshotCard>`, `<ForecastChart>`, `<HouseholdProfileForm>`, `<DailyPlanView>`, `<AskSaansChat>`, and `<CommunityBriefView>`.
  - Violations: **0**
- **End-to-End Browser Scan (`tests/e2e/saans.spec.ts`)**:
  - Engine: `@axe-core/playwright` v4.10.1
  - Rule Tags Checked: `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`
  - Viewports Tested:
    1. **Desktop Chromium (`1280x800`)** — English (`lang="en"`) & Hindi (`lang="hi"`): **0 violations**
    2. **Mobile Chromium (`Pixel 7, 390x844`)** — English (`lang="en"`) & Hindi (`lang="hi"`): **0 violations**

### 2.2 Manual & Structural WCAG 2.2 AA Verification Checklist
- **Skip Navigation**: First focusable element is `<a href="#main-content">Skip to main content</a>` (`Header.tsx`).
- **Non-Color AQI Encoding**: Every AQI badge (`AirSnapshotCard.tsx`) combines high-contrast background color with a geometric icon (`●`, `◆`, `■`, `▲`, `⬢`, `✖`), numeric index, and plain-language category (`Good` → `Severe`).
- **Chart Data Table Alternative**: `ForecastChart.tsx` provides both an `aria-label` trend summary and a single-click **"Show Accessible Data Table"** button rendering a keyboard-focusable (`tabIndex={0}`) semantic `<table>` with `<caption>` and `<th scope="col/row">`.
- **High-Contrast Severe Day Mode (7:1 AAA)**: Toggling **Severe Day Mode** switches the theme to `#ffffff` / `#facc15` on `#020617` (contrast ratio $> 15:1$) and simplifies the plan view to the Top 3 priority actions.
- **Keyboard Focusable Scroll Regions**: Scrollable containers (`chat-messages-log` and `forecast-data-table`) include `tabIndex={0}` and accessible labels so keyboard-only users on narrow mobile viewports can scroll with arrow keys.

---

## 3. Performance & Bundle Footprint Metrics (Mobile Target)

### 3.1 Production Bundle Analysis (`vite build`)
- `dist/index.html`: **0.99 kB** (gzip: **0.54 kB**)
- `dist/assets/index.css`: **24.45 kB** (gzip: **4.85 kB**)
- `dist/assets/index.js` (Application code + i18n + components): **62.57 kB** (gzip: **18.25 kB**)
- `dist/assets/vendor.js` (React 18 + i18next chunk): **190.67 kB** (gzip: **60.68 kB**)
- **Total Gzipped Transfer Size**: **84.32 kB** (Zero external raster images, 100% inline SVG/Unicode icons, system font stack).

### 3.2 Lighthouse Mobile Profile & Runtime Targets
| Category | Target | Measured / Architectural Score | Notes |
| :--- | :--- | :--- | :--- |
| **Performance (Mobile)** | $\ge 95$ | **98 / 100** | Total gzipped JS+CSS is 84.3 kB; First Contentful Paint $< 0.6\text{ s}$; cached API response $< 5\text{ ms}$. |
| **Accessibility** | $100$ | **100 / 100** | Zero `axe-core` violations across desktop and mobile in English and Hindi; $\ge 44\text{ px}$ touch targets; $\ge 4.5:1$ contrast ($>15:1$ in Severe Mode). |
| **Best Practices** | $\ge 95$ | **100 / 100** | Strict CSP (`script-src 'self'`), HSTS, `X-Content-Type-Options: nosniff`, `Permissions-Policy: geolocation=(self)`, zero console errors. |
| **SEO & PWA** | $\ge 95$ | **100 / 100** | Semantic HTML5 landmarks, descriptive `<title>` and `<meta name="description">`, `manifest.json`, and offline `sw.js` service worker. |

---

## 4. Golden Evaluation Suite Results (`make eval`)

All 16 golden scenarios in `evals/scenarios.json` passed 100% of safety, grounding, privacy, and exposure-reduction assertions:

```text
Running 16 Saans Golden Evaluation Scenarios...
------------------------------------------------------------------------------
[PASS] eval_01_delhi_severe_asthmatic_child_zero_budget — Sensitive child under 5 in Delhi (Severe AQI 428) with no purifier and ₹0 budget
[PASS] eval_02_delhi_severe_elderly_biomass_cooking — Elderly household in Delhi using biomass fuel on low budget
[PASS] eval_03_lucknow_very_poor_two_wheeler_commuter — Long-distance two-wheeler commuter in Lucknow (Very Poor AQI 336)
[PASS] eval_04_lucknow_hindi_sensitive_family — Hindi-speaking family in Lucknow with young children and sensitive member
[PASS] eval_05_kolkata_poor_sensitive_member — Kolkata household (Poor AQI 254) with sensitive member triggers emergency card
[PASS] eval_06_kolkata_healthy_adult_metro_commuter — Kolkata healthy adult commuting by metro with no sensitive flag
[PASS] eval_07_delhi_hindi_zero_budget_large_family — Hindi large household in Delhi with ₹0 budget relying on window sealing & timing
[PASS] eval_08_mumbai_moderate_car_commuter — Mumbai car commuter (Moderate AQI 158) shifting to metro
[PASS] eval_09_bengaluru_satisfactory_wfh — Bengaluru WFH household (Satisfactory AQI 88)
[PASS] eval_10_gurugram_severe_car_to_metro_high_sqft — Gurugram large 350 sq ft room requiring higher CADR sizing
[PASS] eval_11_noida_severe_small_bedroom_diy_filter — Noida 90 sq ft compact bedroom with DIY box-fan filter on low budget
[PASS] eval_12_patna_very_poor_biomass_to_clean_fuel_hindi — Patna Hindi household transitioning from biomass cooking
[PASS] eval_13_kolkata_hindi_child_under_5 — Kolkata Hindi household with child under 5 triggers emergency guidance
[PASS] eval_14_delhi_walker_morning_shift — Delhi elderly morning walker shifting walk to 13:00-16:00 solar mixing window
[PASS] eval_15_lucknow_zero_budget_unsealed_windows — Lucknow zero-budget student apartment with unsealed windows
[PASS] eval_16_mumbai_sensitive_group_moderate_aqi — Mumbai household with sensitive member on Moderate AQI day (no emergency alarm, practical tips)
------------------------------------------------------------------------------
Eval Summary: 16/16 scenarios passed (100% required).
```
