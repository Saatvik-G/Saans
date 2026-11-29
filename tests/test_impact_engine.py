"""Unit and Hypothesis property-based tests for the deterministic Impact Engine (>=98% coverage)."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from backend.app.models.domain import (
    AQICategory,
    BudgetBand,
    CommuteMode,
    CookingFuel,
    HourlyForecastPoint,
    HouseholdProfile,
)
from backend.app.services.impact_engine import (
    classify_naqi,
    compute_clean_cooking_impact,
    compute_n95_mask_impact,
    compute_outdoor_time_shift_impact,
    compute_personal_exposure_summary,
    compute_profile_hash,
    compute_room_filtration_impact,
    compute_transport_emission_impact,
    compute_window_sealing_impact,
)
from backend.app.services.sample_data import build_demo_snapshot


def test_classify_naqi_all_bands() -> None:
    assert classify_naqi(35) == (AQICategory.GOOD, "check-circle")
    assert classify_naqi(80) == (AQICategory.SATISFACTORY, "shield-check")
    assert classify_naqi(150) == (AQICategory.MODERATE, "info-circle")
    assert classify_naqi(250) == (AQICategory.POOR, "alert-triangle")
    assert classify_naqi(350) == (AQICategory.VERY_POOR, "alert-octagon")
    assert classify_naqi(450) == (AQICategory.SEVERE, "siren")
    assert classify_naqi(1200) == (AQICategory.SEVERE, "siren")


def test_outdoor_time_shift_flat_and_varied() -> None:
    snap = build_demo_snapshot(28.61, 77.21, "Delhi")
    metric = compute_outdoor_time_shift_impact(snap.hourly_forecast)
    # Peak daylight PM2.5 in Delhi is 366.96 (07:00, 1.32x) and best is 166.8 (14:00, 0.60x) -> 54.5% reduction
    assert metric.reduction_pct == 54.5
    assert metric.post_action_value < metric.baseline_value
    assert metric.range_low_pct <= metric.reduction_pct <= metric.range_high_pct

    # Flat forecast -> 0% reduction
    flat_points = [
        HourlyForecastPoint(
            hour_label="12:00",
            hour_index=22,
            aqi=100,
            pm25_ugm3=50.0,
            pm10_ugm3=90.0,
            category=AQICategory.SATISFACTORY,
        )
    ]
    flat_metric = compute_outdoor_time_shift_impact(flat_points)
    assert flat_metric.reduction_pct == 0.0


def test_n95_mask_impact() -> None:
    m = compute_n95_mask_impact(200.0)
    assert m.reduction_pct == 75.0
    assert m.range_low_pct == 65.0
    assert m.range_high_pct == 85.0
    assert m.post_action_value == 50.0


def test_window_sealing_impact() -> None:
    m = compute_window_sealing_impact(300.0)
    assert 50.0 <= m.reduction_pct <= 60.0
    assert m.post_action_value < m.baseline_value

    m_zero = compute_window_sealing_impact(0.0)
    assert 50.0 <= m_zero.reduction_pct <= 60.0


def test_clean_cooking_impact_all_fuels() -> None:
    m_bio = compute_clean_cooking_impact(CookingFuel.BIOMASS, 60.0)
    m_lpg = compute_clean_cooking_impact(CookingFuel.LPG, 60.0)
    m_ind = compute_clean_cooking_impact(CookingFuel.INDUCTION, 60.0)
    assert m_bio.reduction_pct > m_lpg.reduction_pct
    assert 0.0 <= m_ind.reduction_pct <= 95.0


def test_transport_emission_impact_all_modes() -> None:
    car_t = compute_transport_emission_impact(CommuteMode.CAR, 20.0, can_work_from_home=True)
    bike_t = compute_transport_emission_impact(CommuteMode.TWO_WHEELER, 16.0)
    bus_t = compute_transport_emission_impact(CommuteMode.BUS, 16.0)
    metro_t = compute_transport_emission_impact(CommuteMode.METRO, 16.0)
    walk_t = compute_transport_emission_impact(CommuteMode.WALK, 4.0)

    assert (
        car_t.co2_avoided_kg_per_week
        > bike_t.co2_avoided_kg_per_week
        > bus_t.co2_avoided_kg_per_week
    )
    assert metro_t.co2_avoided_kg_per_week > 0.0
    assert walk_t.co2_avoided_kg_per_week > 0.0


def test_personal_exposure_summary_budgets_and_hash() -> None:
    snap = build_demo_snapshot(28.61, 77.21, "Delhi")
    p_zero = HouseholdProfile(budget_band=BudgetBand.ZERO, has_purifier=False, windows_sealed=False)
    p_mod = HouseholdProfile(
        budget_band=BudgetBand.MODERATE, has_purifier=True, windows_sealed=True
    )

    sum_zero = compute_personal_exposure_summary(snap, p_zero)
    sum_mod = compute_personal_exposure_summary(snap, p_mod)

    assert sum_zero.post_plan_pm25_exposure_ugm3 <= sum_zero.baseline_pm25_exposure_ugm3
    assert sum_mod.post_plan_pm25_exposure_ugm3 <= sum_mod.baseline_pm25_exposure_ugm3
    assert compute_profile_hash(p_zero) != compute_profile_hash(p_mod)


@given(
    area_sqft=st.floats(min_value=50.0, max_value=2000.0, allow_nan=False, allow_infinity=False),
    cadr_low=st.floats(min_value=0.0, max_value=400.0, allow_nan=False, allow_infinity=False),
    cadr_delta=st.floats(min_value=1.0, max_value=600.0, allow_nan=False, allow_infinity=False),
    indoor_pm25=st.floats(min_value=10.0, max_value=800.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=50)
def test_property_room_filtration_monotonicity_and_bounds(
    area_sqft: float,
    cadr_low: float,
    cadr_delta: float,
    indoor_pm25: float,
) -> None:
    """Property test: Higher CADR (more filtration) never increases exposure and stays in [0, 100]%."""
    cadr_high = cadr_low + cadr_delta
    m_low, ach_low, _ = compute_room_filtration_impact(area_sqft, cadr_low, indoor_pm25)
    m_high, ach_high, _ = compute_room_filtration_impact(area_sqft, cadr_high, indoor_pm25)

    assert 0.0 <= m_low.reduction_pct <= 100.0
    assert 0.0 <= m_high.reduction_pct <= 100.0
    assert ach_high >= ach_low
    assert m_high.reduction_pct >= m_low.reduction_pct
    assert m_high.post_action_value <= m_low.post_action_value


@given(
    pm25_val=st.floats(min_value=0.0, max_value=1500.0, allow_nan=False, allow_infinity=False),
    commute_km=st.floats(min_value=0.0, max_value=150.0, allow_nan=False, allow_infinity=False),
    room_sqft=st.floats(min_value=60.0, max_value=1500.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=35)
def test_property_personal_exposure_bounds_and_non_increasing(
    pm25_val: float,
    commute_km: float,
    room_sqft: float,
) -> None:
    """Property test: Following the daily plan never increases 24h PM2.5 exposure and stays in [0, 100]%."""
    snap = build_demo_snapshot(26.85, 80.95, "Lucknow")
    snap.pm25_ugm3 = round(pm25_val, 1)
    prof = HouseholdProfile(
        city="Lucknow",
        daily_commute_km=round(commute_km, 1),
        room_area_sqft=round(room_sqft, 1),
    )
    summary = compute_personal_exposure_summary(snap, prof)
    assert 0.0 <= summary.total_exposure_reduction_pct <= 100.0
    assert summary.post_plan_pm25_exposure_ugm3 <= summary.baseline_pm25_exposure_ugm3
    assert (
        summary.cigarette_heuristic.post_plan_cigarettes_per_day
        <= summary.cigarette_heuristic.baseline_cigarettes_per_day
    )
