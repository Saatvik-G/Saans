"""24-hour time-weighted personal exposure calculator and commute/heuristic builders.

Extracted from `impact_engine.py` to keep every module < 240 lines and every function <= 40 lines
with cyclomatic complexity <= 6, while preserving byte-identical deterministic math.
"""

from __future__ import annotations

from backend.app.constants import (
    BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3,
    CONSTANTS_VERSION,
    COOKING_PM25_ADDITION_UGM3,
    DEFAULT_HEPA_PURIFIER_CADR_M3H,
    DIY_BOX_FAN_FILTER_CADR_M3H,
    INFILTRATION_SEALED_GAPS_WET_MOP,
    INFILTRATION_WINDOWS_CLOSED,
    INFILTRATION_WINDOWS_OPEN,
    N95_REDUCTION_MID_PCT,
    TRANSIT_EXPOSURE_MULTIPLIER,
)
from backend.app.models.domain import (
    AirQualitySnapshot,
    BudgetBand,
    CigaretteEquivalentHeuristic,
    ConfidenceLevel,
    HouseholdProfile,
    ImpactMetric,
    ImpactSummary,
    TransportEmissionImpact,
)


def select_filtration_device(profile: HouseholdProfile) -> tuple[float, str]:
    """Select CADR (m³/h) and device label based on household purifier ownership and budget."""
    if profile.has_purifier or profile.budget_band == BudgetBand.MODERATE:
        return DEFAULT_HEPA_PURIFIER_CADR_M3H, "HEPA Air Purifier"
    if profile.budget_band == BudgetBand.LOW:
        return DIY_BOX_FAN_FILTER_CADR_M3H, "DIY Box-Fan + MERV13/HEPA Filter (Corsi-Rosenthal)"
    return DIY_BOX_FAN_FILTER_CADR_M3H, "DIY Fan-Filter / Sealed Room Setup"


def build_commute_shift_metric(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    transport_impact: TransportEmissionImpact,
    peak_ambient_pm25: float,
) -> ImpactMetric:
    """Compute personal transit microenvironment exposure reduction metric."""
    mult_from = TRANSIT_EXPOSURE_MULTIPLIER[profile.commute_mode.value]
    mult_to = TRANSIT_EXPOSURE_MULTIPLIER[transport_impact.to_mode.value]
    base_pm25 = round(peak_ambient_pm25 * mult_from, 1)
    post_pm25 = round(
        snapshot.best_window.average_pm25_ugm3 * mult_to * (1.0 - N95_REDUCTION_MID_PCT / 100.0),
        1,
    )
    if base_pm25 > 0 and base_pm25 > post_pm25:
        red_pct = round(max(0.0, min(95.0, ((base_pm25 - post_pm25) / base_pm25) * 100.0)), 1)
    else:
        red_pct = N95_REDUCTION_MID_PCT

    return ImpactMetric(
        metric_id="low_emission_commute_shift",
        label=f"Shift commute ({profile.commute_mode.value} → {transport_impact.to_mode.value}) off-peak with N95 mask",
        reduction_pct=red_pct,
        range_low_pct=round(max(0.0, red_pct - 10.0), 1),
        range_high_pct=round(min(95.0, red_pct + 5.0), 1),
        baseline_value=base_pm25,
        post_action_value=post_pm25,
        unit="µg/m³ transit PM2.5",
        formula=(
            f"Saves {transport_impact.co2_avoided_kg_per_week} kg CO2/wk & "
            f"{transport_impact.pm25_avoided_g_per_week} g PM2.5/wk; "
            "C_transit_post = C_offpeak * M_mode * (1 - E_N95)"
        ),
        assumptions=transport_impact.assumptions,
        confidence=ConfidenceLevel.HIGH,
        citation="Goel et al. (2015), Atmos. Environ. 105:78-90; WRI India Transport Emission Factors.",
    )


def compute_24h_microenvironment_exposure(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    transport_impact: TransportEmissionImpact,
    filter_reduction_pct: float,
    avg_ambient_pm25: float,
    peak_ambient_pm25: float,
) -> tuple[float, float, float, float, float]:
    """Compute (baseline_24h, post_plan_24h, indoor_awake_hours, commute_hours, outdoor_hours)."""
    infiltration_base = (
        INFILTRATION_WINDOWS_CLOSED if profile.windows_sealed else INFILTRATION_WINDOWS_OPEN
    )
    cooking_add = COOKING_PM25_ADDITION_UGM3[profile.cooking_fuel.value] * (2.0 / 24.0)
    indoor_base_conc = avg_ambient_pm25 * infiltration_base + cooking_add
    sleep_base_conc = (
        indoor_base_conc * (1.0 - (filter_reduction_pct * 0.5) / 100.0)
        if profile.has_purifier
        else indoor_base_conc
    )

    commute_hours = 0.5 if profile.can_work_from_home else 2.0
    outdoor_hours = 1.5
    indoor_awake_hours = 24.0 - 8.0 - commute_hours - outdoor_hours
    mult_from = TRANSIT_EXPOSURE_MULTIPLIER[profile.commute_mode.value]
    mult_to = TRANSIT_EXPOSURE_MULTIPLIER[transport_impact.to_mode.value]

    baseline_24h = (
        8.0 * sleep_base_conc
        + indoor_awake_hours * indoor_base_conc
        + commute_hours * (peak_ambient_pm25 * mult_from)
        + outdoor_hours * peak_ambient_pm25
    ) / 24.0

    indoor_sealed_conc = avg_ambient_pm25 * INFILTRATION_SEALED_GAPS_WET_MOP
    has_filtration = profile.has_purifier or profile.budget_band in (
        BudgetBand.LOW,
        BudgetBand.MODERATE,
    )
    filtration_mult = 1.0 - (filter_reduction_pct / 100.0) if has_filtration else 1.0
    n95_pass = 1.0 - N95_REDUCTION_MID_PCT / 100.0

    post_plan_24h = (
        8.0 * (indoor_sealed_conc * filtration_mult)
        + indoor_awake_hours * (indoor_sealed_conc * (0.5 * filtration_mult + 0.5))
        + commute_hours * (snapshot.best_window.average_pm25_ugm3 * mult_to * n95_pass)
        + outdoor_hours * (snapshot.best_window.average_pm25_ugm3 * n95_pass)
    ) / 24.0

    return (
        baseline_24h,
        min(baseline_24h, post_plan_24h),
        indoor_awake_hours,
        commute_hours,
        outdoor_hours,
    )


def build_cigarette_heuristic(
    baseline_24h: float,
    post_plan_24h: float,
) -> CigaretteEquivalentHeuristic:
    """Compute clearly labeled Berkeley Earth cigarette-equivalence communication heuristic."""
    base_cigs = round(baseline_24h / BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3, 1)
    post_cigs = round(post_plan_24h / BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3, 1)
    return CigaretteEquivalentHeuristic(
        baseline_cigarettes_per_day=base_cigs,
        post_plan_cigarettes_per_day=post_cigs,
        cigarettes_avoided_per_day=round(max(0.0, base_cigs - post_cigs), 1),
        heuristic_disclaimer=(
            "Communication heuristic only (NOT medical fact): Berkeley Earth estimates ~22 µg/m³ "
            "of 24-hour average PM2.5 exposure corresponds roughly to 1 cigarette/day in population statistical risk."
        ),
        formula="Cigarette_Equivalent = E_24h_PM25 / 22.0 µg/m³",
        confidence=ConfidenceLevel.LOW,
    )


def assemble_impact_summary(
    baseline_24h: float,
    post_plan_24h: float,
    room_ach: float,
    recommended_cadr: float,
    action_impacts: dict[str, ImpactMetric],
    transport_impact: TransportEmissionImpact,
    indoor_awake_hours: float,
    commute_hours: float,
    outdoor_hours: float,
) -> ImpactSummary:
    """Assemble the final validated ImpactSummary model."""
    total_red_pct = (
        0.0
        if baseline_24h <= 0.0
        else round(max(0.0, min(95.0, ((baseline_24h - post_plan_24h) / baseline_24h) * 100.0)), 1)
    )
    return ImpactSummary(
        constants_version=CONSTANTS_VERSION,
        baseline_pm25_exposure_ugm3=round(baseline_24h, 1),
        post_plan_pm25_exposure_ugm3=round(post_plan_24h, 1),
        total_exposure_reduction_pct=total_red_pct,
        exposure_reduction_range_pct=(
            round(max(0.0, total_red_pct - 8.0), 1),
            round(min(95.0, total_red_pct + 6.0), 1),
        ),
        room_ach_with_filtration=room_ach,
        recommended_cadr_m3h=recommended_cadr,
        action_impacts=action_impacts,
        transport_impact=transport_impact,
        cigarette_heuristic=build_cigarette_heuristic(baseline_24h, post_plan_24h),
        exposure_formula=(
            "E_24h = (1/24) * Sum(t_i * C_i * F_microenv_i) across sleep (8h), indoor awake, commute, and outdoor windows"
        ),
        exposure_assumptions=[
            f"24h time budget: 8h sleep, {round(indoor_awake_hours, 1)}h indoor awake, {commute_hours}h commute, {outdoor_hours}h outdoor.",
            "Combines window gap sealing (F_inf=0.34), filtration in occupied room, off-peak outdoor shift, and N95 mask on transit.",
        ],
        confidence=ConfidenceLevel.MEDIUM,
    )
