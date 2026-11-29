"""Golden scenario evaluation runner (`make eval`).

Executes 16 diverse household + AQI + language scenarios and asserts:
1. Coordinates are rounded to 2 decimal places (privacy invariant).
2. All 3 problem-statement action categories are present (`low_emission_routine`, `indoor_air_hack`, `sustainable_alternative`).
3. Indoor plant myth note is explicitly included.
4. Safety disclaimer & emergency symptom card visibility match clinical safety rules.
5. Every unit-qualified numeric claim in the generated plan matches the deterministic Impact Engine ground truth.
6. Monotonicity & bounds: post-plan PM2.5 <= baseline PM2.5 and reduction >= scenario threshold.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from backend.app.config import Settings
from backend.app.models.api import PersonalizedPlanResponse
from backend.app.models.domain import (
    ActionCategory,
    AirQualitySnapshot,
    CoarseLocation,
    HouseholdProfile,
    SupportedLanguage,
)
from backend.app.services.cache import AsyncTTLCache
from backend.app.services.gemini_service import (
    GeminiPlannerService,
    extract_allowed_numbers,
    validate_numeric_claims_in_text,
)
from backend.app.services.sample_data import build_demo_snapshot

_REQUIRED_CATEGORIES = frozenset(
    {
        ActionCategory.LOW_EMISSION_ROUTINE,
        ActionCategory.INDOOR_AIR_HACK,
        ActionCategory.SUSTAINABLE_ALTERNATIVE,
    }
)


def _check_plan_invariants(
    scenario: dict[str, object],
    loc: CoarseLocation,
    prof: HouseholdProfile,
    snapshot: AirQualitySnapshot,
    plan: PersonalizedPlanResponse,
) -> list[str]:
    """Validate privacy, categories, plant myth, safety card, numeric grounding, and exposure bounds."""
    failures: list[str] = []
    if round(loc.lat, 2) != loc.lat or round(loc.lon, 2) != loc.lon:
        failures.append("Location coordinates were not rounded to 2 decimals")

    present_cats = {a.action_category for a in plan.actions}
    if not _REQUIRED_CATEGORIES.issubset(present_cats):
        failures.append(f"Missing action categories: {_REQUIRED_CATEGORIES - present_cats}")

    myth_lower = plan.indoor_plant_myth_note.lower()
    if "plant" not in myth_lower and "पौध" not in myth_lower:
        failures.append("Indoor plant myth note missing")

    if plan.emergency_card.visible != bool(scenario["expect_emergency_card"]):
        failures.append("Emergency card visibility mismatch")
    if not plan.safety_disclaimer:
        failures.append("Safety disclaimer missing")

    allowed = extract_allowed_numbers(snapshot, prof, plan.impact_summary)
    all_texts = [plan.headline_verdict, plan.indoor_plant_myth_note]
    for act in plan.actions:
        all_texts.extend([act.title, act.why, act.evidence_note, *act.steps])
    if not validate_numeric_claims_in_text(all_texts, allowed):
        failures.append("Numeric grounding validation failed")

    imp = plan.impact_summary
    if imp.post_plan_pm25_exposure_ugm3 > imp.baseline_pm25_exposure_ugm3:
        failures.append("Post-plan exposure exceeded baseline exposure")
    min_red = float(str(scenario["min_reduction_pct"]))
    if imp.total_exposure_reduction_pct < min_red:
        failures.append(f"Total reduction {imp.total_exposure_reduction_pct}% below {min_red}%")
    return failures


async def evaluate_scenario(
    scenario: dict[str, object],
    planner: GeminiPlannerService,
) -> tuple[bool, list[str]]:
    """Run assertions for a single golden evaluation scenario."""
    loc = CoarseLocation.model_validate(scenario["location"])
    prof = HouseholdProfile.model_validate(scenario["profile"])
    lang = SupportedLanguage(str(scenario["language"]))
    snapshot = build_demo_snapshot(loc.lat, loc.lon, loc.city)
    plan = await planner.generate_personalized_plan(snapshot, prof, lang)
    failures = _check_plan_invariants(scenario, loc, prof, snapshot, plan)
    return (len(failures) == 0, failures)


async def run_all_evals() -> int:
    """Load scenarios.json, evaluate all scenarios, and print summary table."""
    scenarios_path = Path(__file__).resolve().parent / "scenarios.json"
    scenarios: list[dict[str, object]] = json.loads(scenarios_path.read_text(encoding="utf-8"))

    settings = Settings(gemini_api_key="")
    cache = AsyncTTLCache[PersonalizedPlanResponse](ttl_seconds=60.0)
    planner = GeminiPlannerService(settings=settings, plan_cache=cache)

    passed = 0
    print(f"Running {len(scenarios)} Saans Golden Evaluation Scenarios...")
    print("-" * 78)
    for sc in scenarios:
        ok, errors = await evaluate_scenario(sc, planner)
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {sc['id']} — {sc['description']}")
        if ok:
            passed += 1
        else:
            for err in errors:
                print(f"       -> {err}")
    print("-" * 78)
    print(f"Eval Summary: {passed}/{len(scenarios)} scenarios passed (100% required).")
    return 0 if passed == len(scenarios) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(run_all_evals()))
