"""Deterministic Impact Engine for Saans.

Pure, side-effect-free calculations for PM2.5 exposure reduction, room ACH/CADR sizing,
time-weighted daily exposure scores, transport emission avoidance, and communication heuristics.
Never delegates numerical calculation to an LLM.
"""

from __future__ import annotations

import hashlib

from backend.app.constants import (
    ACH_NATURAL_INFILTRATION_CLOSED,
    COMMUTE_DAYS_PER_WEEK,
    COOKING_PM25_ADDITION_UGM3,
    DEFAULT_ROOM_HEIGHT_M,
    INFILTRATION_SEALED_GAPS_WET_MOP,
    INFILTRATION_WINDOWS_CLOSED,
    INFILTRATION_WINDOWS_OPEN,
    N95_REDUCTION_MAX_PCT,
    N95_REDUCTION_MID_PCT,
    N95_REDUCTION_MIN_PCT,
    NAQI_BANDS,
    PM25_NATURAL_DEPOSITION_RATE,
    SQFT_TO_SQM,
    TRANSPORT_CO2_G_PER_PKM,
    TRANSPORT_PM25_MG_PER_PKM,
)
from backend.app.models.domain import (
    AirQualitySnapshot,
    AQICategory,
    CommuteMode,
    ConfidenceLevel,
    CookingFuel,
    HourlyForecastPoint,
    HouseholdProfile,
    ImpactMetric,
    ImpactSummary,
    TransportEmissionImpact,
)
from backend.app.services.exposure_calculator import (
    assemble_impact_summary,
    build_commute_shift_metric,
    compute_24h_microenvironment_exposure,
    select_filtration_device,
)

_ICON_MAP: dict[AQICategory, str] = {
    AQICategory.GOOD: "check-circle",
    AQICategory.SATISFACTORY: "shield-check",
    AQICategory.MODERATE: "info-circle",
    AQICategory.POOR: "alert-triangle",
    AQICategory.VERY_POOR: "alert-octagon",
    AQICategory.SEVERE: "siren",
}


def classify_naqi(aqi: int) -> tuple[AQICategory, str]:
    """Map an AQI value to its plain-language NAQI category and non-color icon."""
    clamped = max(0, min(1000, aqi))
    cat = AQICategory.SEVERE
    for low, high, label, _desc in NAQI_BANDS:
        if low <= clamped <= high:
            cat = AQICategory(label)
            break
    return cat, _ICON_MAP[cat]


def compute_outdoor_time_shift_impact(
    hourly_forecast: list[HourlyForecastPoint],
) -> ImpactMetric:
    """Compute exposure reduction (%) from shifting outdoor activity from peak to best daylight hour."""
    daylight_points = [p for p in hourly_forecast if 6 <= p.hour_index <= 20] or hourly_forecast
    peak_pm25 = max(p.pm25_ugm3 for p in daylight_points)
    best_pm25 = min(p.pm25_ugm3 for p in daylight_points)

    reduction_pct = (
        0.0
        if peak_pm25 <= 0.0 or peak_pm25 <= best_pm25
        else round(max(0.0, min(95.0, ((peak_pm25 - best_pm25) / peak_pm25) * 100.0)), 1)
    )
    return ImpactMetric(
        metric_id="shift_outdoor_window",
        label="Shift outdoor errands/walk from smog peak to lowest-PM2.5 daylight window",
        reduction_pct=reduction_pct,
        range_low_pct=round(max(0.0, reduction_pct - 6.0), 1),
        range_high_pct=round(min(95.0, reduction_pct + 6.0), 1),
        baseline_value=round(peak_pm25, 1),
        post_action_value=round(best_pm25, 1),
        unit="µg/m³ PM2.5",
        formula="Reduction (%) = ((C_peak_daylight - C_best_daylight) / C_peak_daylight) * 100",
        assumptions=[
            "Compares 1 hour of outdoor activity during peak daylight PM2.5 vs. lowest daylight PM2.5 hour.",
            "Assumes identical breathing ventilation rate across both windows.",
        ],
        confidence=ConfidenceLevel.HIGH,
        citation="Hourly dispersion cycle based on Google Air Quality / CPCB diurnal boundary-layer profile.",
    )


def compute_n95_mask_impact(outdoor_pm25_ugm3: float) -> ImpactMetric:
    """Compute conservative real-world PM2.5 filtration impact of a well-fitted N95/FFP2 respirator."""
    safe_pm25 = max(0.0, outdoor_pm25_ugm3)
    reduction_pct = N95_REDUCTION_MID_PCT
    return ImpactMetric(
        metric_id="wear_n95_respirator",
        label="Wear a well-fitted N95 / FFP2 respirator outdoors and during transit",
        reduction_pct=reduction_pct,
        range_low_pct=N95_REDUCTION_MIN_PCT,
        range_high_pct=N95_REDUCTION_MAX_PCT,
        baseline_value=round(safe_pm25, 1),
        post_action_value=round(safe_pm25 * (1.0 - reduction_pct / 100.0), 1),
        unit="µg/m³ inhaled PM2.5",
        formula="C_inhaled = C_ambient * (1 - E_fit), where E_fit in [0.65, 0.85] (midpoint 0.75)",
        assumptions=[
            "Uses conservative real-world consumer facial-seal leakage (15%–35% inward leakage) rather than ideal 95% media rating.",
            "Requires nose-clip molding and two-strap head seal (no cloth/surgical mask substitution).",
        ],
        confidence=ConfidenceLevel.HIGH,
        citation="Cherrie et al. (2018), Occup. Environ. Med. 75(6):446-452; NIOSH 42 CFR Part 84.",
    )


def compute_room_filtration_impact(
    room_area_sqft: float,
    cadr_m3h: float,
    indoor_unfiltered_pm25_ugm3: float,
    device_label: str = "HEPA Purifier",
) -> tuple[ImpactMetric, float, float]:
    """Compute indoor PM2.5 reduction from HEPA or DIY Corsi-Rosenthal filtration."""
    clamped_area_sqft = max(40.0, min(5000.0, room_area_sqft))
    clamped_cadr = max(0.0, min(3000.0, cadr_m3h))
    safe_indoor_pm25 = max(0.0, indoor_unfiltered_pm25_ugm3)

    volume_m3 = clamped_area_sqft * SQFT_TO_SQM * DEFAULT_ROOM_HEIGHT_M
    recommended_cadr = round(volume_m3 * 4.8, 1)
    ach_filter = clamped_cadr / volume_m3 if volume_m3 > 0 else 0.0
    baseline_loss_rate = ACH_NATURAL_INFILTRATION_CLOSED + PM25_NATURAL_DEPOSITION_RATE
    reduction_fraction = (
        0.0 if ach_filter <= 0.0 else ach_filter / (ach_filter + baseline_loss_rate)
    )
    reduction_pct = round(max(0.0, min(95.0, reduction_fraction * 100.0)), 1)

    metric = ImpactMetric(
        metric_id="indoor_air_filtration",
        label=f"Run {device_label} (CADR {round(clamped_cadr)} m³/h) in {round(clamped_area_sqft)} sq ft room with doors/windows closed",
        reduction_pct=reduction_pct,
        range_low_pct=round(max(0.0, reduction_pct - 8.0), 1),
        range_high_pct=round(min(95.0, reduction_pct + 5.0), 1),
        baseline_value=round(safe_indoor_pm25, 1),
        post_action_value=round(safe_indoor_pm25 * (1.0 - reduction_pct / 100.0), 1),
        unit="µg/m³ indoor PM2.5",
        formula=(
            "ACH_filter = CADR / (Area_m2 * Height_m); "
            "Reduction (%) = (ACH_filter / (ACH_filter + lambda_inf + k_dep)) * 100"
        ),
        assumptions=[
            f"Room volume estimated at {round(volume_m3, 1)} m³ (ceiling height {DEFAULT_ROOM_HEIGHT_M} m).",
            f"Closed-window natural air exchange lambda_inf = {ACH_NATURAL_INFILTRATION_CLOSED}/h, deposition k_dep = {PM25_NATURAL_DEPOSITION_RATE}/h.",
            f"Delivering {round(ach_filter, 2)} filtration air changes per hour (target >= 4.8 ACH requires CADR >= {recommended_cadr} m³/h).",
        ],
        confidence=ConfidenceLevel.MEDIUM,
        citation="Nazaroff (2004), Indoor Air 14(s7):175-183; Dal Porto et al. (2022), Aerosol Sci. Tech. 56(6):564-572.",
    )
    return metric, round(ach_filter, 2), recommended_cadr


def compute_window_sealing_impact(ambient_peak_pm25_ugm3: float) -> ImpactMetric:
    """Compute indoor PM2.5 reduction from closing windows, sealing gaps, and wet-mopping during smog peaks."""
    safe_ambient = max(0.0, ambient_peak_pm25_ugm3)
    open_indoor = safe_ambient * INFILTRATION_WINDOWS_OPEN
    sealed_indoor = safe_ambient * INFILTRATION_SEALED_GAPS_WET_MOP
    base_ratio = (
        INFILTRATION_WINDOWS_OPEN - INFILTRATION_SEALED_GAPS_WET_MOP
    ) / INFILTRATION_WINDOWS_OPEN
    reduction_pct = (
        round(base_ratio * 100.0, 1)
        if open_indoor <= 0.0
        else round(((open_indoor - sealed_indoor) / open_indoor) * 100.0, 1)
    )
    return ImpactMetric(
        metric_id="window_sealing_and_wet_mop",
        label="Keep windows shut during peak hours, seal frame gaps, and wet-mop floors (₹0 hack)",
        reduction_pct=reduction_pct,
        range_low_pct=round(max(0.0, reduction_pct - 10.0), 1),
        range_high_pct=round(min(90.0, reduction_pct + 8.0), 1),
        baseline_value=round(open_indoor, 1),
        post_action_value=round(sealed_indoor, 1),
        unit="µg/m³ indoor PM2.5",
        formula="Reduction (%) = ((F_inf_open - F_inf_sealed) / F_inf_open) * 100 = ((0.78 - 0.34) / 0.78) * 100",
        assumptions=[
            "Ventilated/unsealed room infiltration factor F_inf_open = 0.78.",
            "Closed windows + cloth/tape draft sealing + wet-mopping (no dry sweeping) lowers F_inf_sealed to 0.34.",
            "Assumes no indoor combustion sources (incense, mosquito coils, frying without exhaust).",
        ],
        confidence=ConfidenceLevel.MEDIUM,
        citation="Chen & Zhao (2011), Atmospheric Environment 45(2):275-288; IIT Delhi residential I/O studies.",
    )


def compute_clean_cooking_impact(
    current_fuel: CookingFuel,
    baseline_indoor_pm25_ugm3: float,
) -> ImpactMetric:
    """Compute indoor PM2.5 peak reduction from cleaner cooking practices or induction shift."""
    fuel_add = COOKING_PM25_ADDITION_UGM3.get(current_fuel.value, 14.0)
    effective_spike = fuel_add if fuel_add > 0.0 else 25.0
    total_before = max(1.0, baseline_indoor_pm25_ugm3 + effective_spike)
    total_after = max(0.5, baseline_indoor_pm25_ugm3)
    reduction_pct = round(
        max(0.0, min(95.0, ((total_before - total_after) / total_before) * 100.0)), 1
    )
    label = (
        "Replace biomass/chulha cooking with induction or ventilated LPG"
        if current_fuel == CookingFuel.BIOMASS
        else "Use induction/kettle for boiling & exhaust fan during LPG cooking; avoid incense/coils"
    )
    return ImpactMetric(
        metric_id="clean_cooking_and_no_incense",
        label=label,
        reduction_pct=reduction_pct,
        range_low_pct=round(max(0.0, reduction_pct - 7.0), 1),
        range_high_pct=round(min(95.0, reduction_pct + 7.0), 1),
        baseline_value=round(total_before, 1),
        post_action_value=round(total_after, 1),
        unit="µg/m³ cooking-hour PM2.5",
        formula="Reduction (%) = (Delta_C_combustion / (C_indoor_base + Delta_C_combustion)) * 100",
        assumptions=[
            f"Cooking fuel '{current_fuel.value}' adds ~{round(effective_spike, 1)} µg/m³ during active cooking/incense hours.",
            "Switching to electric induction or running kitchen exhaust + cross-ventilation removes indoor combustion spike.",
        ],
        confidence=ConfidenceLevel.MEDIUM,
        citation="WHO Guidelines for Indoor Air Quality: Household Fuel Combustion (2014); CEEW India.",
    )


def compute_transport_emission_impact(
    from_mode: CommuteMode,
    daily_commute_km: float,
    can_work_from_home: bool = False,
    households_count: int = 1,
) -> TransportEmissionImpact:
    """Compute weekly CO2 (kg) and PM2.5 (g) emissions avoided by shifting commute mode."""
    safe_km = max(0.0, daily_commute_km)
    safe_households = max(1, households_count)
    to_mode = (
        CommuteMode.METRO
        if can_work_from_home or from_mode != CommuteMode.WALK
        else CommuteMode.WALK
    )
    weekly_km = round(safe_km * COMMUTE_DAYS_PER_WEEK * safe_households, 1)

    co2_from = TRANSPORT_CO2_G_PER_PKM[from_mode.value]
    co2_to = TRANSPORT_CO2_G_PER_PKM[to_mode.value]
    if co2_from <= co2_to:
        diff_co2_g = max(0.0, TRANSPORT_CO2_G_PER_PKM["car"] - co2_from)
        diff_pm25_mg = max(
            0.0, TRANSPORT_PM25_MG_PER_PKM["car"] - TRANSPORT_PM25_MG_PER_PKM[from_mode.value]
        )
        formula_note = (
            f"Weekly avoided vs private car baseline = {weekly_km} km/wk * "
            f"({TRANSPORT_CO2_G_PER_PKM['car']} - {co2_from}) g CO2/pkm"
        )
    else:
        diff_co2_g = co2_from - co2_to
        diff_pm25_mg = max(
            0.0,
            TRANSPORT_PM25_MG_PER_PKM[from_mode.value] - TRANSPORT_PM25_MG_PER_PKM[to_mode.value],
        )
        formula_note = (
            f"Avoided = Weekly_km ({weekly_km}) * (EF_{from_mode.value} [{co2_from} g/km] - "
            f"EF_{to_mode.value} [{co2_to} g/km])"
        )

    return TransportEmissionImpact(
        from_mode=from_mode,
        to_mode=to_mode,
        weekly_distance_km=weekly_km,
        co2_avoided_kg_per_week=round((weekly_km * diff_co2_g) / 1000.0, 2),
        pm25_avoided_g_per_week=round((weekly_km * diff_pm25_mg) / 1000.0, 2),
        formula=formula_note,
        assumptions=[
            f"Based on {safe_km} km/day round-trip commute across {COMMUTE_DAYS_PER_WEEK} workdays/week for {safe_households} household(s).",
            "Includes tailpipe exhaust + brake/tire resuspendable PM2.5 factors from ARAI & WRI India.",
        ],
        confidence=ConfidenceLevel.HIGH if safe_km > 0 else ConfidenceLevel.LOW,
        citation="WRI India GHG Program Transport Emission Factors; ARAI Emission Factor Project.",
    )


def compute_personal_exposure_summary(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
) -> ImpactSummary:
    """Compute full 24-hour time-weighted baseline vs. post-plan PM2.5 exposure and action impacts."""
    hourly = snapshot.hourly_forecast
    avg_ambient_pm25 = sum(p.pm25_ugm3 for p in hourly) / len(hourly)
    peak_ambient_pm25 = max(p.pm25_ugm3 for p in hourly)
    closed_indoor_pm25 = avg_ambient_pm25 * INFILTRATION_WINDOWS_CLOSED

    cadr, device_name = select_filtration_device(profile)
    filter_metric, room_ach, recommended_cadr = compute_room_filtration_impact(
        room_area_sqft=profile.room_area_sqft,
        cadr_m3h=cadr,
        indoor_unfiltered_pm25_ugm3=closed_indoor_pm25,
        device_label=device_name,
    )
    transport_impact = compute_transport_emission_impact(
        from_mode=profile.commute_mode,
        daily_commute_km=profile.daily_commute_km,
        can_work_from_home=profile.can_work_from_home,
        households_count=1,
    )
    action_impacts = {
        "window_sealing_and_wet_mop": compute_window_sealing_impact(peak_ambient_pm25),
        "low_emission_commute_shift": build_commute_shift_metric(
            snapshot, profile, transport_impact, peak_ambient_pm25
        ),
        "shift_outdoor_window": compute_outdoor_time_shift_impact(hourly),
        "wear_n95_respirator": compute_n95_mask_impact(peak_ambient_pm25),
        "indoor_air_filtration": filter_metric,
        "clean_cooking_and_no_incense": compute_clean_cooking_impact(
            profile.cooking_fuel, closed_indoor_pm25
        ),
    }
    base_24h, post_24h, awake_h, commute_h, outdoor_h = compute_24h_microenvironment_exposure(
        snapshot=snapshot,
        profile=profile,
        transport_impact=transport_impact,
        filter_reduction_pct=filter_metric.reduction_pct,
        avg_ambient_pm25=avg_ambient_pm25,
        peak_ambient_pm25=peak_ambient_pm25,
    )
    return assemble_impact_summary(
        baseline_24h=base_24h,
        post_plan_24h=post_24h,
        room_ach=room_ach,
        recommended_cadr=recommended_cadr,
        action_impacts=action_impacts,
        transport_impact=transport_impact,
        indoor_awake_hours=awake_h,
        commute_hours=commute_h,
        outdoor_hours=outdoor_h,
    )


def compute_profile_hash(profile: HouseholdProfile) -> str:
    """Create a deterministic cache key hash for a coarse household profile."""
    return hashlib.sha256(profile.model_dump_json().encode("utf-8")).hexdigest()[:16]
