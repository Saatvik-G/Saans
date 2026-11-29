"""Deterministic Impact Engine for Saans.

Pure, side-effect-free calculations for PM2.5 exposure reduction, room ACH/CADR sizing,
time-weighted daily exposure scores, transport emission avoidance, and communication heuristics.
Never delegates numerical calculation to an LLM.
"""

from __future__ import annotations

import hashlib

from backend.app.constants import (
    ACH_NATURAL_INFILTRATION_CLOSED,
    BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3,
    COMMUTE_DAYS_PER_WEEK,
    CONSTANTS_VERSION,
    COOKING_PM25_ADDITION_UGM3,
    DEFAULT_HEPA_PURIFIER_CADR_M3H,
    DEFAULT_ROOM_HEIGHT_M,
    DIY_BOX_FAN_FILTER_CADR_M3H,
    INFILTRATION_SEALED_GAPS_WET_MOP,
    INFILTRATION_WINDOWS_CLOSED,
    INFILTRATION_WINDOWS_OPEN,
    N95_REDUCTION_MAX_PCT,
    N95_REDUCTION_MID_PCT,
    N95_REDUCTION_MIN_PCT,
    NAQI_BANDS,
    PM25_NATURAL_DEPOSITION_RATE,
    SQFT_TO_SQM,
    TRANSIT_EXPOSURE_MULTIPLIER,
    TRANSPORT_CO2_G_PER_PKM,
    TRANSPORT_PM25_MG_PER_PKM,
)
from backend.app.models.domain import (
    AirQualitySnapshot,
    AQICategory,
    BudgetBand,
    CigaretteEquivalentHeuristic,
    CommuteMode,
    ConfidenceLevel,
    CookingFuel,
    HourlyForecastPoint,
    HouseholdProfile,
    ImpactMetric,
    ImpactSummary,
    TransportEmissionImpact,
)


def classify_naqi(aqi: int) -> tuple[AQICategory, str]:
    """Map an AQI value to its plain-language NAQI category and non-color icon."""
    clamped = max(0, min(1000, aqi))
    for low, high, label, _desc in NAQI_BANDS:
        if low <= clamped <= high:
            cat = AQICategory(label)
            break
    else:
        cat = AQICategory.SEVERE

    icon_map: dict[AQICategory, str] = {
        AQICategory.GOOD: "check-circle",
        AQICategory.SATISFACTORY: "shield-check",
        AQICategory.MODERATE: "info-circle",
        AQICategory.POOR: "alert-triangle",
        AQICategory.VERY_POOR: "alert-octagon",
        AQICategory.SEVERE: "siren",
    }
    return cat, icon_map[cat]


def compute_outdoor_time_shift_impact(
    hourly_forecast: list[HourlyForecastPoint],
) -> ImpactMetric:
    """Compute exposure reduction (%) from shifting outdoor activity from peak to best daylight hour."""
    daylight_points = [p for p in hourly_forecast if 6 <= p.hour_index <= 20]
    if not daylight_points:
        daylight_points = hourly_forecast

    peak_pm25 = max(p.pm25_ugm3 for p in daylight_points)
    best_pm25 = min(p.pm25_ugm3 for p in daylight_points)

    if peak_pm25 <= 0.0 or peak_pm25 <= best_pm25:
        reduction_pct = 0.0
    else:
        reduction_pct = round(
            max(0.0, min(95.0, ((peak_pm25 - best_pm25) / peak_pm25) * 100.0)),
            1,
        )

    low_pct = round(max(0.0, reduction_pct - 6.0), 1)
    high_pct = round(min(95.0, reduction_pct + 6.0), 1)

    return ImpactMetric(
        metric_id="shift_outdoor_window",
        label="Shift outdoor errands/walk from smog peak to lowest-PM2.5 daylight window",
        reduction_pct=reduction_pct,
        range_low_pct=low_pct,
        range_high_pct=high_pct,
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
    post_val = round(safe_pm25 * (1.0 - reduction_pct / 100.0), 1)

    return ImpactMetric(
        metric_id="wear_n95_respirator",
        label="Wear a well-fitted N95 / FFP2 respirator outdoors and during transit",
        reduction_pct=reduction_pct,
        range_low_pct=N95_REDUCTION_MIN_PCT,
        range_high_pct=N95_REDUCTION_MAX_PCT,
        baseline_value=round(safe_pm25, 1),
        post_action_value=post_val,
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
    """Compute indoor PM2.5 reduction from HEPA or DIY Corsi-Rosenthal filtration.

    Returns (ImpactMetric, effective_ach, recommended_cadr_m3h).
    Monotonicity guarantee: larger CADR or smaller room area never decreases reduction_pct.
    """
    clamped_area_sqft = max(40.0, min(5000.0, room_area_sqft))
    clamped_cadr = max(0.0, min(3000.0, cadr_m3h))
    safe_indoor_pm25 = max(0.0, indoor_unfiltered_pm25_ugm3)

    area_sqm = clamped_area_sqft * SQFT_TO_SQM
    volume_m3 = area_sqm * DEFAULT_ROOM_HEIGHT_M

    # Recommended CADR for 4.8 air changes per hour (AHAM / CPCB severe smog guidance)
    recommended_cadr = round(volume_m3 * 4.8, 1)

    ach_filter = clamped_cadr / volume_m3 if volume_m3 > 0 else 0.0
    baseline_loss_rate = ACH_NATURAL_INFILTRATION_CLOSED + PM25_NATURAL_DEPOSITION_RATE

    if ach_filter <= 0.0:
        reduction_fraction = 0.0
    else:
        reduction_fraction = ach_filter / (ach_filter + baseline_loss_rate)

    reduction_pct = round(max(0.0, min(95.0, reduction_fraction * 100.0)), 1)
    low_pct = round(max(0.0, reduction_pct - 8.0), 1)
    high_pct = round(min(95.0, reduction_pct + 5.0), 1)
    post_pm25 = round(safe_indoor_pm25 * (1.0 - reduction_pct / 100.0), 1)

    metric = ImpactMetric(
        metric_id="indoor_air_filtration",
        label=f"Run {device_label} (CADR {round(clamped_cadr)} m³/h) in {round(clamped_area_sqft)} sq ft room with doors/windows closed",
        reduction_pct=reduction_pct,
        range_low_pct=low_pct,
        range_high_pct=high_pct,
        baseline_value=round(safe_indoor_pm25, 1),
        post_action_value=post_pm25,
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

    if open_indoor <= 0.0:
        reduction_pct = round(
            (
                (INFILTRATION_WINDOWS_OPEN - INFILTRATION_SEALED_GAPS_WET_MOP)
                / INFILTRATION_WINDOWS_OPEN
            )
            * 100.0,
            1,
        )
    else:
        reduction_pct = round(((open_indoor - sealed_indoor) / open_indoor) * 100.0, 1)

    low_pct = round(max(0.0, reduction_pct - 10.0), 1)
    high_pct = round(min(90.0, reduction_pct + 8.0), 1)

    return ImpactMetric(
        metric_id="window_sealing_and_wet_mop",
        label="Keep windows shut during peak hours, seal frame gaps, and wet-mop floors (₹0 hack)",
        reduction_pct=reduction_pct,
        range_low_pct=low_pct,
        range_high_pct=high_pct,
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
    # If already induction, model avoiding incense/coils/unvented frying (+25 ug/m3 spike)
    effective_spike = fuel_add if fuel_add > 0.0 else 25.0
    total_before = max(1.0, baseline_indoor_pm25_ugm3 + effective_spike)
    total_after = max(0.5, baseline_indoor_pm25_ugm3)

    reduction_pct = round(
        max(0.0, min(95.0, ((total_before - total_after) / total_before) * 100.0)),
        1,
    )
    low_pct = round(max(0.0, reduction_pct - 7.0), 1)
    high_pct = round(min(95.0, reduction_pct + 7.0), 1)

    label = (
        "Replace biomass/chulha cooking with induction or ventilated LPG"
        if current_fuel == CookingFuel.BIOMASS
        else "Use induction/kettle for boiling & exhaust fan during LPG cooking; avoid incense/coils"
    )

    return ImpactMetric(
        metric_id="clean_cooking_and_no_incense",
        label=label,
        reduction_pct=reduction_pct,
        range_low_pct=low_pct,
        range_high_pct=high_pct,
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

    # Determine cleaner target mode
    if can_work_from_home and from_mode in (CommuteMode.CAR, CommuteMode.TWO_WHEELER) or from_mode == CommuteMode.CAR or from_mode == CommuteMode.TWO_WHEELER or from_mode == CommuteMode.BUS:
        to_mode = CommuteMode.METRO
    else:
        to_mode = CommuteMode.WALK if from_mode == CommuteMode.WALK else CommuteMode.METRO

    weekly_km = round(safe_km * COMMUTE_DAYS_PER_WEEK * safe_households, 1)

    co2_from = TRANSPORT_CO2_G_PER_PKM[from_mode.value]
    co2_to = TRANSPORT_CO2_G_PER_PKM[to_mode.value]
    # If already on metro/walk, compare against baseline private car commute to show avoided emissions
    if co2_from <= co2_to:
        effective_diff_co2_g = max(0.0, TRANSPORT_CO2_G_PER_PKM["car"] - co2_from)
        effective_diff_pm25_mg = max(
            0.0, TRANSPORT_PM25_MG_PER_PKM["car"] - TRANSPORT_PM25_MG_PER_PKM[from_mode.value]
        )
        formula_note = (
            f"Weekly avoided vs private car baseline = {weekly_km} km/wk * "
            f"({TRANSPORT_CO2_G_PER_PKM['car']} - {co2_from}) g CO2/pkm"
        )
    else:
        effective_diff_co2_g = co2_from - co2_to
        effective_diff_pm25_mg = max(
            0.0,
            TRANSPORT_PM25_MG_PER_PKM[from_mode.value] - TRANSPORT_PM25_MG_PER_PKM[to_mode.value],
        )
        formula_note = (
            f"Avoided = Weekly_km ({weekly_km}) * (EF_{from_mode.value} [{co2_from} g/km] - "
            f"EF_{to_mode.value} [{co2_to} g/km])"
        )

    co2_kg = round((weekly_km * effective_diff_co2_g) / 1000.0, 2)
    pm25_g = round((weekly_km * effective_diff_pm25_mg) / 1000.0, 2)

    return TransportEmissionImpact(
        from_mode=from_mode,
        to_mode=to_mode,
        weekly_distance_km=weekly_km,
        co2_avoided_kg_per_week=co2_kg,
        pm25_avoided_g_per_week=pm25_g,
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

    # 1. Individual action impacts
    shift_metric = compute_outdoor_time_shift_impact(hourly)
    mask_metric = compute_n95_mask_impact(peak_ambient_pm25)
    window_metric = compute_window_sealing_impact(peak_ambient_pm25)

    # Choose filtration device based on profile ownership and budget band
    if profile.has_purifier or profile.budget_band == BudgetBand.MODERATE:
        cadr = DEFAULT_HEPA_PURIFIER_CADR_M3H
        device_name = "HEPA Air Purifier"
    elif profile.budget_band == BudgetBand.LOW:
        cadr = DIY_BOX_FAN_FILTER_CADR_M3H
        device_name = "DIY Box-Fan + MERV13/HEPA Filter (Corsi-Rosenthal)"
    else:
        # Zero budget still shows what a DIY filter would achieve while relying on window sealing
        cadr = DIY_BOX_FAN_FILTER_CADR_M3H
        device_name = "DIY Fan-Filter / Sealed Room Setup"

    closed_indoor_pm25 = avg_ambient_pm25 * INFILTRATION_WINDOWS_CLOSED
    filter_metric, room_ach, recommended_cadr = compute_room_filtration_impact(
        room_area_sqft=profile.room_area_sqft,
        cadr_m3h=cadr,
        indoor_unfiltered_pm25_ugm3=closed_indoor_pm25,
        device_label=device_name,
    )

    cooking_metric = compute_clean_cooking_impact(
        current_fuel=profile.cooking_fuel,
        baseline_indoor_pm25_ugm3=closed_indoor_pm25,
    )

    transport_impact = compute_transport_emission_impact(
        from_mode=profile.commute_mode,
        daily_commute_km=profile.daily_commute_km,
        can_work_from_home=profile.can_work_from_home,
        households_count=1,
    )

    # Commute transit personal exposure reduction metric
    transit_mult_from = TRANSIT_EXPOSURE_MULTIPLIER[profile.commute_mode.value]
    transit_mult_to = TRANSIT_EXPOSURE_MULTIPLIER[transport_impact.to_mode.value]
    commute_base_pm25 = round(peak_ambient_pm25 * transit_mult_from, 1)
    # Combining cleaner mode + N95 mask on commute
    commute_post_pm25 = round(
        snapshot.best_window.average_pm25_ugm3
        * transit_mult_to
        * (1.0 - N95_REDUCTION_MID_PCT / 100.0),
        1,
    )
    if commute_base_pm25 > 0 and commute_base_pm25 > commute_post_pm25:
        commute_red_pct = round(
            max(
                0.0,
                min(95.0, ((commute_base_pm25 - commute_post_pm25) / commute_base_pm25) * 100.0),
            ),
            1,
        )
    else:
        commute_red_pct = N95_REDUCTION_MID_PCT

    commute_metric = ImpactMetric(
        metric_id="low_emission_commute_shift",
        label=f"Shift commute ({profile.commute_mode.value} → {transport_impact.to_mode.value}) off-peak with N95 mask",
        reduction_pct=commute_red_pct,
        range_low_pct=round(max(0.0, commute_red_pct - 10.0), 1),
        range_high_pct=round(min(95.0, commute_red_pct + 5.0), 1),
        baseline_value=commute_base_pm25,
        post_action_value=commute_post_pm25,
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

    # 2. 24-Hour Time-Weighted Personal Exposure Score
    # Schedule split: 20h indoors (8h sleep + 12h awake), 2h commute, 2h outdoor errands/activity
    infiltration_base = (
        INFILTRATION_WINDOWS_CLOSED if profile.windows_sealed else INFILTRATION_WINDOWS_OPEN
    )
    cooking_daily_avg_add = COOKING_PM25_ADDITION_UGM3[profile.cooking_fuel.value] * (2.0 / 24.0)

    indoor_base_conc = avg_ambient_pm25 * infiltration_base + cooking_daily_avg_add
    if profile.has_purifier:
        # Already has purifier for 8h sleep at baseline
        sleep_base_conc = indoor_base_conc * (1.0 - (filter_metric.reduction_pct * 0.5) / 100.0)
    else:
        sleep_base_conc = indoor_base_conc

    commute_hours = 0.5 if profile.can_work_from_home else 2.0
    outdoor_hours = 1.5
    indoor_awake_hours = 24.0 - 8.0 - commute_hours - outdoor_hours

    baseline_24h = (
        8.0 * sleep_base_conc
        + indoor_awake_hours * indoor_base_conc
        + commute_hours * (peak_ambient_pm25 * transit_mult_from)
        + outdoor_hours * peak_ambient_pm25
    ) / 24.0

    # Post-plan microenvironment concentrations
    indoor_sealed_conc = avg_ambient_pm25 * INFILTRATION_SEALED_GAPS_WET_MOP
    if profile.has_purifier or profile.budget_band in (BudgetBand.LOW, BudgetBand.MODERATE):
        filtration_mult = 1.0 - (filter_metric.reduction_pct / 100.0)
    else:
        filtration_mult = 1.0

    sleep_post_conc = indoor_sealed_conc * filtration_mult
    awake_post_conc = indoor_sealed_conc * (0.5 * filtration_mult + 0.5)
    commute_post_conc = (
        snapshot.best_window.average_pm25_ugm3
        * transit_mult_to
        * (1.0 - N95_REDUCTION_MID_PCT / 100.0)
    )
    outdoor_post_conc = snapshot.best_window.average_pm25_ugm3 * (
        1.0 - N95_REDUCTION_MID_PCT / 100.0
    )

    post_plan_24h = (
        8.0 * sleep_post_conc
        + indoor_awake_hours * awake_post_conc
        + commute_hours * commute_post_conc
        + outdoor_hours * outdoor_post_conc
    ) / 24.0

    # Guarantee post_plan_24h <= baseline_24h
    post_plan_24h = min(baseline_24h, post_plan_24h)

    if baseline_24h <= 0.0:
        total_red_pct = 0.0
    else:
        total_red_pct = round(
            max(0.0, min(95.0, ((baseline_24h - post_plan_24h) / baseline_24h) * 100.0)),
            1,
        )

    range_low = round(max(0.0, total_red_pct - 8.0), 1)
    range_high = round(min(95.0, total_red_pct + 6.0), 1)

    # 3. Berkeley Earth cigarette-equivalence communication heuristic
    base_cigs = round(baseline_24h / BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3, 1)
    post_cigs = round(post_plan_24h / BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3, 1)
    avoided_cigs = round(max(0.0, base_cigs - post_cigs), 1)

    cig_heuristic = CigaretteEquivalentHeuristic(
        baseline_cigarettes_per_day=base_cigs,
        post_plan_cigarettes_per_day=post_cigs,
        cigarettes_avoided_per_day=avoided_cigs,
        heuristic_disclaimer=(
            "Communication heuristic only (NOT medical fact): Berkeley Earth estimates ~22 µg/m³ "
            "of 24-hour average PM2.5 exposure corresponds roughly to 1 cigarette/day in population statistical risk."
        ),
        formula="Cigarette_Equivalent = E_24h_PM25 / 22.0 µg/m³",
        confidence=ConfidenceLevel.LOW,
    )

    action_impacts = {
        "window_sealing_and_wet_mop": window_metric,
        "low_emission_commute_shift": commute_metric,
        "shift_outdoor_window": shift_metric,
        "wear_n95_respirator": mask_metric,
        "indoor_air_filtration": filter_metric,
        "clean_cooking_and_no_incense": cooking_metric,
    }

    return ImpactSummary(
        constants_version=CONSTANTS_VERSION,
        baseline_pm25_exposure_ugm3=round(baseline_24h, 1),
        post_plan_pm25_exposure_ugm3=round(post_plan_24h, 1),
        total_exposure_reduction_pct=total_red_pct,
        exposure_reduction_range_pct=(range_low, range_high),
        room_ach_with_filtration=room_ach,
        recommended_cadr_m3h=recommended_cadr,
        action_impacts=action_impacts,
        transport_impact=transport_impact,
        cigarette_heuristic=cig_heuristic,
        exposure_formula=(
            "E_24h = (1/24) * Sum(t_i * C_i * F_microenv_i) across sleep (8h), indoor awake, commute, and outdoor windows"
        ),
        exposure_assumptions=[
            f"24h time budget: 8h sleep, {round(indoor_awake_hours, 1)}h indoor awake, {commute_hours}h commute, {outdoor_hours}h outdoor.",
            "Combines window gap sealing (F_inf=0.34), filtration in occupied room, off-peak outdoor shift, and N95 mask on transit.",
        ],
        confidence=ConfidenceLevel.MEDIUM,
    )


def compute_profile_hash(profile: HouseholdProfile) -> str:
    """Create a deterministic cache key hash for a coarse household profile."""
    canonical = profile.model_dump_json()
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
