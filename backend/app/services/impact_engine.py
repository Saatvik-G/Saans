"""Deterministic Impact Engine for Saans (pure Python, zero LLM numerical delegation)."""

from __future__ import annotations

import hashlib

from backend.app.constants import (
    ACH_NATURAL_INFILTRATION_CLOSED,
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
)
from backend.app.models.domain import (
    AirQualitySnapshot,
    AQICategory,
    ConfidenceLevel,
    CookingFuel,
    HourlyForecastPoint,
    HouseholdProfile,
    ImpactMetric,
    ImpactSummary,
)
from backend.app.services.exposure_calculator import (
    MAX_REDUCTION_CAP_PCT,
    assemble_impact_summary,
    build_commute_shift_metric,
    compute_24h_microenvironment_exposure,
    compute_transport_emission_impact,
    select_filtration_device,
)

__all__ = [
    "classify_naqi", "compute_clean_cooking_impact", "compute_n95_mask_impact",
    "compute_outdoor_time_shift_impact", "compute_personal_exposure_summary",
    "compute_profile_hash", "compute_room_filtration_impact",
    "compute_transport_emission_impact", "compute_window_sealing_impact",
]

MIN_ROOM_AREA_SQFT, MAX_ROOM_AREA_SQFT = 40.0, 5000.0
MAX_CADR_M3H, TARGET_ROOM_ACH = 3000.0, 4.8

_ICON_MAP: dict[AQICategory, str] = {
    AQICategory.GOOD: "check-circle", AQICategory.SATISFACTORY: "shield-check",
    AQICategory.MODERATE: "info-circle", AQICategory.POOR: "alert-triangle",
    AQICategory.VERY_POOR: "alert-octagon", AQICategory.SEVERE: "siren",
}


def _bounded_range(
    pct: float, minus: float, plus: float, cap: float = MAX_REDUCTION_CAP_PCT
) -> tuple[float, float]:
    return round(max(0.0, pct - minus), 1), round(min(cap, pct + plus), 1)


def classify_naqi(aqi: int) -> tuple[AQICategory, str]:
    """Map an AQI value to its plain-language NAQI category and non-color icon."""
    clamped = max(0, min(1000, aqi))
    cat = AQICategory.SEVERE
    for low, high, label, _desc in NAQI_BANDS:
        if low <= clamped <= high:
            cat = AQICategory(label)
            break
    return cat, _ICON_MAP[cat]


def compute_outdoor_time_shift_impact(hourly_forecast: list[HourlyForecastPoint]) -> ImpactMetric:
    """Compute exposure reduction (%) from shifting outdoor activity from peak to best daylight hour."""
    pts = [p for p in hourly_forecast if 6 <= p.hour_index <= 20] or hourly_forecast
    peak, best = max(p.pm25_ugm3 for p in pts), min(p.pm25_ugm3 for p in pts)
    pct = 0.0 if peak <= 0.0 or peak <= best else round(max(0.0, min(MAX_REDUCTION_CAP_PCT, ((peak - best) / peak) * 100.0)), 1)
    low, high = _bounded_range(pct, 6.0, 6.0)
    return ImpactMetric(
        metric_id="shift_outdoor_window",
        label="Shift outdoor errands/walk from smog peak to lowest-PM2.5 daylight window",
        reduction_pct=pct,
        range_low_pct=low,
        range_high_pct=high,
        baseline_value=round(peak, 1),
        post_action_value=round(best, 1),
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
    return ImpactMetric(
        metric_id="wear_n95_respirator",
        label="Wear a well-fitted N95 / FFP2 respirator outdoors and during transit",
        reduction_pct=N95_REDUCTION_MID_PCT,
        range_low_pct=N95_REDUCTION_MIN_PCT,
        range_high_pct=N95_REDUCTION_MAX_PCT,
        baseline_value=round(safe_pm25, 1),
        post_action_value=round(safe_pm25 * (1.0 - N95_REDUCTION_MID_PCT / 100.0), 1),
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
    area = max(MIN_ROOM_AREA_SQFT, min(MAX_ROOM_AREA_SQFT, room_area_sqft))
    cadr, safe_pm25 = max(0.0, min(MAX_CADR_M3H, cadr_m3h)), max(0.0, indoor_unfiltered_pm25_ugm3)
    vol_m3 = area * SQFT_TO_SQM * DEFAULT_ROOM_HEIGHT_M
    rec_cadr, ach = round(vol_m3 * TARGET_ROOM_ACH, 1), (cadr / vol_m3 if vol_m3 > 0 else 0.0)
    loss = ACH_NATURAL_INFILTRATION_CLOSED + PM25_NATURAL_DEPOSITION_RATE
    pct = round(
        max(0.0, min(MAX_REDUCTION_CAP_PCT, (0.0 if ach <= 0 else ach / (ach + loss)) * 100.0)), 1
    )
    low, high = _bounded_range(pct, 8.0, 5.0)
    metric = ImpactMetric(
        metric_id="indoor_air_filtration",
        label=f"Run {device_label} (CADR {round(cadr)} m³/h) in {round(area)} sq ft room with doors/windows closed",
        reduction_pct=pct,
        range_low_pct=low,
        range_high_pct=high,
        baseline_value=round(safe_pm25, 1),
        post_action_value=round(safe_pm25 * (1.0 - pct / 100.0), 1),
        unit="µg/m³ indoor PM2.5",
        formula="ACH_filter = CADR / (Area_m2 * Height_m); Reduction (%) = (ACH_filter / (ACH_filter + lambda_inf + k_dep)) * 100",
        assumptions=[
            f"Room volume estimated at {round(vol_m3, 1)} m³ (ceiling height {DEFAULT_ROOM_HEIGHT_M} m).",
            f"Closed-window natural air exchange lambda_inf = {ACH_NATURAL_INFILTRATION_CLOSED}/h, deposition k_dep = {PM25_NATURAL_DEPOSITION_RATE}/h.",
            f"Delivering {round(ach, 2)} filtration air changes per hour (target >= 4.8 ACH requires CADR >= {rec_cadr} m³/h).",
        ],
        confidence=ConfidenceLevel.MEDIUM,
        citation="Nazaroff (2004), Indoor Air 14(s7):175-183; Dal Porto et al. (2022), Aerosol Sci. Tech. 56(6):564-572.",
    )
    return metric, round(ach, 2), rec_cadr


def compute_window_sealing_impact(ambient_peak_pm25_ugm3: float) -> ImpactMetric:
    """Compute indoor PM2.5 reduction from closing windows, sealing gaps, and wet-mopping during smog peaks."""
    amb = max(0.0, ambient_peak_pm25_ugm3)
    open_in, sealed_in = amb * INFILTRATION_WINDOWS_OPEN, amb * INFILTRATION_SEALED_GAPS_WET_MOP
    ratio = (INFILTRATION_WINDOWS_OPEN - INFILTRATION_SEALED_GAPS_WET_MOP) / INFILTRATION_WINDOWS_OPEN
    pct = round(ratio * 100.0, 1) if open_in <= 0.0 else round(((open_in - sealed_in) / open_in) * 100.0, 1)
    low, high = _bounded_range(pct, 10.0, 8.0, cap=90.0)
    return ImpactMetric(
        metric_id="window_sealing_and_wet_mop",
        label="Keep windows shut during peak hours, seal frame gaps, and wet-mop floors (₹0 hack)",
        reduction_pct=pct,
        range_low_pct=low,
        range_high_pct=high,
        baseline_value=round(open_in, 1),
        post_action_value=round(sealed_in, 1),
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
    current_fuel: CookingFuel, baseline_indoor_pm25_ugm3: float
) -> ImpactMetric:
    """Compute indoor PM2.5 peak reduction from cleaner cooking practices or induction shift."""
    fuel_add = COOKING_PM25_ADDITION_UGM3.get(current_fuel.value, 14.0)
    spike = fuel_add if fuel_add > 0.0 else 25.0
    before, after = max(1.0, baseline_indoor_pm25_ugm3 + spike), max(0.5, baseline_indoor_pm25_ugm3)
    pct = round(max(0.0, min(MAX_REDUCTION_CAP_PCT, ((before - after) / before) * 100.0)), 1)
    low, high = _bounded_range(pct, 7.0, 7.0)
    label = (
        "Replace biomass/chulha cooking with induction or ventilated LPG"
        if current_fuel == CookingFuel.BIOMASS
        else "Use induction/kettle for boiling & exhaust fan during LPG cooking; avoid incense/coils"
    )
    return ImpactMetric(
        metric_id="clean_cooking_and_no_incense",
        label=label,
        reduction_pct=pct,
        range_low_pct=low,
        range_high_pct=high,
        baseline_value=round(before, 1),
        post_action_value=round(after, 1),
        unit="µg/m³ cooking-hour PM2.5",
        formula="Reduction (%) = (Delta_C_combustion / (C_indoor_base + Delta_C_combustion)) * 100",
        assumptions=[
            f"Cooking fuel '{current_fuel.value}' adds ~{round(spike, 1)} µg/m³ during active cooking/incense hours.",
            "Switching to electric induction or running kitchen exhaust + cross-ventilation removes indoor combustion spike.",
        ],
        confidence=ConfidenceLevel.MEDIUM,
        citation="WHO Guidelines for Indoor Air Quality: Household Fuel Combustion (2014); CEEW India.",
    )


def compute_personal_exposure_summary(
    snapshot: AirQualitySnapshot, profile: HouseholdProfile
) -> ImpactSummary:
    """Compute full 24-hour time-weighted baseline vs. post-plan PM2.5 exposure and action impacts."""
    hourly = snapshot.hourly_forecast
    avg_pm25 = sum(p.pm25_ugm3 for p in hourly) / len(hourly)
    peak_pm25, closed_in = max(p.pm25_ugm3 for p in hourly), avg_pm25 * INFILTRATION_WINDOWS_CLOSED
    cadr, device = select_filtration_device(profile)
    filt_m, room_ach, rec_cadr = compute_room_filtration_impact(
        profile.room_area_sqft, cadr, closed_in, device
    )
    transport = compute_transport_emission_impact(
        profile.commute_mode, profile.daily_commute_km, profile.can_work_from_home, 1
    )
    impacts = {
        "window_sealing_and_wet_mop": compute_window_sealing_impact(peak_pm25),
        "low_emission_commute_shift": build_commute_shift_metric(snapshot, profile, transport, peak_pm25),
        "shift_outdoor_window": compute_outdoor_time_shift_impact(hourly),
        "wear_n95_respirator": compute_n95_mask_impact(peak_pm25),
        "indoor_air_filtration": filt_m,
        "clean_cooking_and_no_incense": compute_clean_cooking_impact(profile.cooking_fuel, closed_in),
    }
    base_24h, post_24h, awake_h, comm_h, out_h = compute_24h_microenvironment_exposure(
        snapshot, profile, transport, filt_m.reduction_pct, avg_pm25, peak_pm25
    )
    return assemble_impact_summary(base_24h, post_24h, room_ach, rec_cadr, impacts, transport, awake_h, comm_h, out_h)


def compute_profile_hash(profile: HouseholdProfile) -> str:
    """Create a deterministic cache key hash for a coarse household profile."""
    return hashlib.sha256(profile.model_dump_json().encode("utf-8")).hexdigest()[:16]
