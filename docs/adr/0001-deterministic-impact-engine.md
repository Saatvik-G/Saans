# ADR 0001: Deterministic Impact Engine Paired with Post-Validated Gemini 2.5 Flash

- **Status**: Accepted
- **Date**: 2026-11-29

## Context
Users relying on an air-quality and sustainability assistant during severe winter smog need trustworthy, repeatable numbers for PM2.5 exposure reduction (%), Clean Air Delivery Rate (CADR) sizing, and weekly $\text{CO}_2$ / $\text{PM}_{2.5}$ transport savings. Allowing a Large Language Model (LLM) to invent or perform free-form arithmetic risks hallucinated percentages, false precision, or unsafe guidance (e.g., claiming houseplants purify PM2.5 smog).

## Decision
1. **Pure Python Deterministic Impact Engine (`backend/app/services/impact_engine.py`)**: All quantitative calculations—diurnal outdoor window shift reduction, N95 fit-adjusted filtration range ($65\%\text{–}85\%$, midpoint $75\%$), room steady-state mass-balance filtration ($\text{ACH} = \text{CADR} / V$), window sealing infiltration factors ($F_{\text{inf}}: 0.78 \rightarrow 0.34$), 24-hour time-weighted personal exposure scores, and passenger-km transport emissions—are computed deterministically using versioned, cited constants in `backend/app/constants.py`.
2. **Auditability in UI**: Every metric returned by the API includes its `formula`, `assumptions[]`, `citation`, and `confidence` level (`high` / `medium` / `low`), rendered inside an expandable *"How was this calculated?"* drawer.
3. **LLM Grounding & Post-Validation Gate (`backend/app/services/gemini_service.py`)**: `gemini-2.5-flash` receives the deterministic `ImpactSummary` payload as immutable ground truth via XML-delimited context and a strict Pydantic `response_schema`. After generation, `validate_numeric_claims_in_text()` extracts every unit-qualified number (`%`, `µg/m³`, `kg`, `m³/h`, `ACH`) and verifies it exists in the supplied impact payload. Any hallucinated number triggers a single retry followed by a deterministic localized template plan.

## Consequences
- **Positive**: Zero numerical hallucinations; 100% reproducible impact metrics verified by `hypothesis` property-based tests for monotonicity and bounds ($0\text{–}100\%$).
- **Positive**: Combines the narrative tailoring and multilingual fluency (English + Hindi) of `gemini-2.5-flash` with scientific mass-balance rigor.
