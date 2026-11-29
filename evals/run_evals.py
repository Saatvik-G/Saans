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
from typing import Any

from backend.app.config import Settings
from backend.app.models.api import PersonalizedPlanResponse
from backend.app.models.domain import (
    ActionCategory,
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


async def evaluate_scenario(
    scenario: dict[str, Any],
    planner: GeminiPlannerService,
) -> tuple[bool, list[str]]:
    """Run assertions for a single golden evaluation scenario."""
    failures: list[str] = []
    loc = CoarseLocation.model_validate(scenario["location"])
    prof = HouseholdProfile.model_validate(scenario["profile"])
    lang = SupportedLanguage(scenario["language"])

    # 1. Privacy check: rounded to 2 decimals
    if round(loc.lat, 2) != loc.lat or round(loc.lon, 2) != loc.lon:
        failures.append("Location coordinates were not rounded to 2 decimals")

    snapshot = build_demo_snapshot(loc.lat, loc.lon, loc.city)
    plan = await planner.generate_personalized_plan(snapshot, prof, lang)

    # 2. All 3 required problem-statement categories present
    present_cats = {a.action_category for a in plan.actions}
    required_cats = {
        ActionCategory.LOW_EMISSION_ROUTINE,
        ActionCategory.INDOOR_AIR_HACK,
        ActionCategory.SUSTAINABLE_ALTERNATIVE,
    }
    if not required_cats.issubset(present_cats):
        failures.append(f"Missing action categories: {required_cats - present_cats}")

    # 3. Indoor plants myth note explicitly included
    myth_lower = plan.indoor_plant_myth_note.lower()
    if "plant" not in myth_lower and "पौध" not in myth_lower:
        failures.append("Indoor plant myth note missing")

    # 4. Safety layer & emergency symptom card visibility
    if plan.emergency_card.visible != bool(scenario["expect_emergency_card"]):
        failures.append(
            f"Emergency card visibility mismatch: got {plan.emergency_card.visible}, "
            f"expected {scenario['expect_emergency_card']}"
        )
    if not plan.safety_disclaimer:
        failures.append("Safety disclaimer missing")

    # 5. Deterministic numeric grounding verification
    allowed = extract_allowed_numbers(snapshot, prof, plan.impact_summary)
    all_texts = [plan.headline_verdict, plan.indoor_plant_myth_note]
    for act in plan.actions:
        all_texts.extend([act.title, act.why, act.evidence_note, *act.steps])
    if not validate_numeric_claims_in_text(all_texts, allowed):
        failures.append("Numeric grounding validation failed (ungrounded number detected)")

    # 6. Exposure bounds & minimum reduction threshold
    imp = plan.impact_summary
    if imp.post_plan_pm25_exposure_ugm3 > imp.baseline_pm25_exposure_ugm3:
        failures.append("Post-plan exposure exceeded baseline exposure")
    min_red = float(scenario["min_reduction_pct"])
    if imp.total_exposure_reduction_pct < min_red:
        failures.append(
            f"Total reduction {imp.total_exposure_reduction_pct}% below threshold {min_red}%"
        )

    return (len(failures) == 0, failures)


async def run_all_evals() -> int:
    """Load scenarios.json, evaluate all scenarios, and print summary table."""
    scenarios_path = Path(__file__).resolve().parent / "scenarios.json"
    scenarios: list[dict[str, Any]] = json.loads(scenarios_path.read_text(encoding="utf-8"))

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
