# Contributing to Saans ("breath")

Thank you for contributing to **Saans**. To maintain our strict quality, security, accessibility, and deterministic grounding standards, please follow these engineering guidelines.

---

## 1. Architectural Invariants (Protected Baselines)

1. **Deterministic Impact Engine (`backend/app/services/impact_engine.py` & `exposure_calculator.py`)**:
   - The LLM (`gemini-2.5-flash`) **never invents numeric claims**. Every exposure reduction percentage, $\mu\text{g/m}^3$ concentration, room CADR/ACH figure, and $\text{kg CO}_2$ / $\text{g PM}_{2.5}$ transport metric must be computed deterministically from cited constants in `backend/app/constants.py`.
   - Any change to `impact_engine.py` or `plan_templates.py` must pass all 16 golden scenarios in `python -m evals.run_evals`.
2. **Clean Layering & Module Boundaries**:
   - **Backend**: `api/v1/routes.py` (HTTP transport) $\rightarrow$ `services/*` (business orchestration & deterministic calculation) $\rightarrow$ `profile_repo.py` / `http_client.py` (persistence & upstream I/O). Route handlers must contain no business logic.
   - **Frontend**: `hooks/*` (state & API lifecycle) $\rightarrow$ `components/*` (presentational views $\le 150$ lines) $\rightarrow$ `utils/*` & `services/*` (pure styling, storage, and HTTP client). Presentational components must not call `fetch` directly.
3. **Zero Type Escape Hatches**:
   - Do not introduce `Any`, `# type: ignore`, `as any`, or `as never` in production modules. Use `typing.Protocol`, generics, or narrow type guards.
4. **Privacy & Security**:
   - Coordinates must be rounded to **2 decimal places** ($\approx 1.1\text{ km}$) at ingestion.
   - Never log raw GPS coordinates, user chat bodies, or health sensitivity flags.
5. **Accessibility (WCAG 2.2 AA & 7:1 Severe Mode)**:
   - Every AQI status indicator must combine **color + geometric symbol + text**.
   - All interactive controls must maintain a minimum $44 \times 44\text{ px}$ touch target (`min-h-[44px]`).
   - Run `npm test` (`jest-axe`) and `npm run test:e2e` (`@axe-core/playwright`) before opening a pull request.

---

## 2. Local Development & Verification Workflow

```bash
# Install Python and Node dependencies
make setup

# Run all linters and strict typecheckers (ruff, mypy --strict, eslint, tsc, prettier)
make lint

# Run backend unit/property tests, frontend vitest + jest-axe suite, and 16 golden evals
make test

# Build production frontend bundle
npm run build
```

All checks in `make lint`, `make test`, and `make eval` must pass with zero warnings before merging.
