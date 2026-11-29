"""24-hour time-weighted personal exposure calculator and microenvironment builders."""

from __future__ import annotations

from backend.app.constants import (
    BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3,
    COMMUTE_DAYS_PER_WEEK,
    CONSTANTS_VERSION,
    COOKING_PM25_ADDITION_UGM3,
    DEFAULT_HEPA_PURIFIER_CADR_M3H,
    DIY_BOX_FAN_FILTER_CADR_M3H,
    INFILTRATION_SEALED_GAPS_WET_MOP,
    INFILTRATION_WINDOWS_CLOSED,
    INFILTRATION_WINDOWS_OPEN,
    N95_REDUCTION_MID_PCT,
    TRANSIT_EXPOSURE_MULTIPLIER,
    TRANSPORT_CO2_G_PER_PKM,
    TRANSPORT_PM25_MG_PER_PKM,
)
from backend.app.models.domain import (
    AirQualitySnapshot,
    BudgetBand,
    CigaretteEquivalentHeuristic,
    CommuteMode,
    ConfidenceLevel,
    HouseholdProfile,
    ImpactMetric,
    ImpactSummary,
    TransportEmissionImpact,
)

HOURS_PER_DAY = 24.0
SLEEP_HOURS = 8.0
COOKING_ACTIVE_HOURS = 2.0
DEFAULT_COMMUTE_HOURS = 2.0
WFH_COMMUTE_HOURS = 0.5
DEFAULT_OUTDOOR_HOURS = 1.5
MAX_REDUCTION_CAP_PCT = 95.0


def select_filtration_device(profile: HouseholdProfile) -> tuple[float, str]:
    """Select CADR (m³/h) and device label based on household purifier ownership and budget."""
    if profile.has_purifier or profile.budget_band == BudgetBand.MODERATE:
        return DEFAULT_HEPA_PURIFIER_CADR_M3H, "HEPA Air Purifier"
    if profile.budget_band == BudgetBand.LOW:
        return DIY_BOX_FAN_FILTER_CADR_M3H, "DIY Box-Fan + MERV13/HEPA Filter (Corsi-Rosenthal)"
    return DIY_BOX_FAN_FILTER_CADR_M3H, "DIY Fan-Filter / Sealed Room Setup"


def _compute_emission_deltas(
    from_mode: CommuteMode, to_mode: CommuteMode, weekly_km: float
) -> tuple[float, float, str]:
    """Return (diff_co2_g, diff_pm25_mg, formula_note) for a commute mode transition."""
    co2_from = TRANSPORT_CO2_G_PER_PKM[from_mode.value]
    co2_to = TRANSPORT_CO2_G_PER_PKM[to_mode.value]
    if co2_from <= co2_to:
        return (
            max(0.0, TRANSPORT_CO2_G_PER_PKM["car"] - co2_from),
            max(0.0, TRANSPORT_PM25_MG_PER_PKM["car"] - TRANSPORT_PM25_MG_PER_PKM[from_mode.value]),
            f"Weekly avoided vs private car baseline = {weekly_km} km/wk * ({TRANSPORT_CO2_G_PER_PKM['car']} - {co2_from}) g CO2/pkm",
        )
    return (
        co2_from - co2_to,
        max(
            0.0,
            TRANSPORT_PM25_MG_PER_PKM[from_mode.value] - TRANSPORT_PM25_MG_PER_PKM[to_mode.value],
        ),
        f"Avoided = Weekly_km ({weekly_km}) * (EF_{from_mode.value} [{co2_from} g/km] - EF_{to_mode.value} [{co2_to} g/km])",
    )


def compute_transport_emission_impact(
    from_mode: CommuteMode,
    daily_commute_km: float,
    can_work_from_home: bool = False,
    households_count: int = 1,
) -> TransportEmissionImpact:
    """Compute weekly CO2 (kg) and PM2.5 (g) emissions avoided by shifting commute mode."""
    _ = can_work_from_home
    safe_km, safe_hh = max(0.0, daily_commute_km), max(1, households_count)
    to_mode = CommuteMode.WALK if from_mode == CommuteMode.WALK else CommuteMode.METRO
    weekly_km = round(safe_km * COMMUTE_DAYS_PER_WEEK * safe_hh, 1)
    diff_co2, diff_pm25, formula = _compute_emission_deltas(from_mode, to_mode, weekly_km)
    return TransportEmissionImpact(
        from_mode=from_mode,
        to_mode=to_mode,
        weekly_distance_km=weekly_km,
        co2_avoided_kg_per_week=round((weekly_km * diff_co2) / 1000.0, 2),
        pm25_avoided_g_per_week=round((weekly_km * diff_pm25) / 1000.0, 2),
        formula=formula,
        assumptions=[
            f"Based on {safe_km} km/day round-trip commute across {COMMUTE_DAYS_PER_WEEK} workdays/week for {safe_hh} household(s).",
            "Includes tailpipe exhaust + brake/tire resuspendable PM2.5 factors from ARAI & WRI India.",
        ],
        confidence=ConfidenceLevel.HIGH if safe_km > 0 else ConfidenceLevel.LOW,
        citation="WRI India GHG Program Transport Emission Factors; ARAI Emission Factor Project.",
    )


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
        snapshot.best_window.average_pm25_ugm3 * mult_to * (1.0 - N95_REDUCTION_MID_PCT / 100.0), 1
    )
    red_pct = (
        round(
            max(0.0, min(MAX_REDUCTION_CAP_PCT, ((base_pm25 - post_pm25) / base_pm25) * 100.0)), 1
        )
        if base_pm25 > 0 and base_pm25 > post_pm25
        else N95_REDUCTION_MID_PCT
    )
    return ImpactMetric(
        metric_id="low_emission_commute_shift",
        label=f"Shift commute ({profile.commute_mode.value} → {transport_impact.to_mode.value}) off-peak with N95 mask",
        reduction_pct=red_pct,
        range_low_pct=round(max(0.0, red_pct - 10.0), 1),
        range_high_pct=round(min(MAX_REDUCTION_CAP_PCT, red_pct + 5.0), 1),
        baseline_value=base_pm25,
        post_action_value=post_pm25,
        unit="µg/m³ transit PM2.5",
        formula=f"Saves {transport_impact.co2_avoided_kg_per_week} kg CO2/wk & {transport_impact.pm25_avoided_g_per_week} g PM2.5/wk; C_transit_post = C_offpeak * M_mode * (1 - E_N95)",
        assumptions=transport_impact.assumptions,
        confidence=ConfidenceLevel.HIGH,
        citation="Goel et al. (2015), Atmos. Environ. 105:78-90; WRI India Transport Emission Factors.",
    )


def _compute_baseline_24h_dose(
    profile: HouseholdProfile,
    avg_pm25: float,
    peak_pm25: float,
    filt_red_pct: float,
    awake_h: float,
    comm_h: float,
    mult_from: float,
) -> float:
    inf = INFILTRATION_WINDOWS_CLOSED if profile.windows_sealed else INFILTRATION_WINDOWS_OPEN
    cook = COOKING_PM25_ADDITION_UGM3[profile.cooking_fuel.value] * (COOKING_ACTIVE_HOURS / HOURS_PER_DAY)
    in_base = avg_pm25 * inf + cook
    sleep_base = in_base * (1.0 - (filt_red_pct * 0.5) / 100.0) if profile.has_purifier else in_base
    return (
        SLEEP_HOURS * sleep_base
        + awake_h * in_base
        + comm_h * (peak_pm25 * mult_from)
        + DEFAULT_OUTDOOR_HOURS * peak_pm25
    ) / HOURS_PER_DAY


def compute_24h_microenvironment_exposure(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    transport_impact: TransportEmissionImpact,
    filter_reduction_pct: float,
    avg_ambient_pm25: float,
    peak_ambient_pm25: float,
) -> tuple[float, float, float, float, float]:
    """Compute (baseline_24h, post_plan_24h, indoor_awake_hours, commute_hours, outdoor_hours)."""
    comm_h = WFH_COMMUTE_HOURS if profile.can_work_from_home else DEFAULT_COMMUTE_HOURS
    awake_h = HOURS_PER_DAY - SLEEP_HOURS - comm_h - DEFAULT_OUTDOOR_HOURS
    mult_from = TRANSIT_EXPOSURE_MULTIPLIER[profile.commute_mode.value]
    mult_to = TRANSIT_EXPOSURE_MULTIPLIER[transport_impact.to_mode.value]
    base_24h = _compute_baseline_24h_dose(
        profile,
        avg_ambient_pm25,
        peak_ambient_pm25,
        filter_reduction_pct,
        awake_h,
        comm_h,
        mult_from,
    )
    sealed = avg_ambient_pm25 * INFILTRATION_SEALED_GAPS_WET_MOP
    has_filt = profile.has_purifier or profile.budget_band in (BudgetBand.LOW, BudgetBand.MODERATE)
    f_mult = 1.0 - (filter_reduction_pct / 100.0) if has_filt else 1.0
    n95_pass = 1.0 - N95_REDUCTION_MID_PCT / 100.0
    best_pm25 = snapshot.best_window.average_pm25_ugm3
    post_24h = (
        SLEEP_HOURS * (sealed * f_mult)
        + awake_h * (sealed * (0.5 * f_mult + 0.5))
        + comm_h * (best_pm25 * mult_to * n95_pass)
        + DEFAULT_OUTDOOR_HOURS * (best_pm25 * n95_pass)
    ) / HOURS_PER_DAY
    return base_24h, min(base_24h, post_24h), awake_h, comm_h, DEFAULT_OUTDOOR_HOURS


def build_cigarette_heuristic(
    baseline_24h: float, post_plan_24h: float
) -> CigaretteEquivalentHeuristic:
    """Compute clearly labeled Berkeley Earth cigarette-equivalence communication heuristic."""
    base_cigs = round(baseline_24h / BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3, 1)
    post_cigs = round(post_plan_24h / BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3, 1)
    return CigaretteEquivalentHeuristic(
        baseline_cigarettes_per_day=base_cigs,
        post_plan_cigarettes_per_day=post_cigs,
        cigarettes_avoided_per_day=round(max(0.0, base_cigs - post_cigs), 1),
        heuristic_disclaimer="Communication heuristic only (NOT medical fact): Berkeley Earth estimates ~22 µg/m³ of 24-hour average PM2.5 exposure corresponds roughly to 1 cigarette/day in population statistical risk.",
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
    red_pct = 0.0 if baseline_24h <= 0.0 else round(max(0.0, min(MAX_REDUCTION_CAP_PCT, ((baseline_24h - post_plan_24h) / baseline_24h) * 100.0)), 1)
    return ImpactSummary(
        constants_version=CONSTANTS_VERSION,
        baseline_pm25_exposure_ugm3=round(baseline_24h, 1),
        post_plan_pm25_exposure_ugm3=round(post_plan_24h, 1),
        total_exposure_reduction_pct=red_pct,
        exposure_reduction_range_pct=(round(max(0.0, red_pct - 8.0), 1), round(min(MAX_REDUCTION_CAP_PCT, red_pct + 6.0), 1)),
        room_ach_with_filtration=room_ach,
        recommended_cadr_m3h=recommended_cadr,
        action_impacts=action_impacts,
        transport_impact=transport_impact,
        cigarette_heuristic=build_cigarette_heuristic(baseline_24h, post_plan_24h),
        exposure_formula="E_24h = (1/24) * Sum(t_i * C_i * F_microenv_i) across sleep (8h), indoor awake, commute, and outdoor windows",
        exposure_assumptions=[
            f"24h time budget: 8h sleep, {round(indoor_awake_hours, 1)}h indoor awake, {commute_hours}h commute, {outdoor_hours}h outdoor.",
            "Combines window gap sealing (F_inf=0.34), filtration in occupied room, off-peak outdoor shift, and N95 mask on transit.",
        ],
        confidence=ConfidenceLevel.MEDIUM,
    )
