"""Realistic cached sample datasets for Delhi, Lucknow, and Kolkata (Demo & Offline Fallback Mode).

Reflects winter smog diurnal boundary-layer dynamics:
- Morning inversion peak (06:00–10:00)
- Afternoon solar mixing dip (13:00–16:00 — best outdoor window)
- Late-evening traffic + radiative cooling peak (20:00–23:00)
"""

from __future__ import annotations

from datetime import UTC, datetime

from backend.app.models.api import LocationSuggestion
from backend.app.models.domain import (
    AirQualitySnapshot,
    CoarseLocation,
    HourlyForecastPoint,
    TimeWindowRecommendation,
)
from backend.app.services.impact_engine import classify_naqi

BEST_WINDOW_HOURS = (13, 16, "13:00", "16:00")
WORST_WINDOW_HOURS = (6, 10, "06:00", "10:00")

DEMO_LOCATIONS: list[LocationSuggestion] = [
    LocationSuggestion(
        name="Delhi", state_or_country="NCT of Delhi, India", lat=28.61, lon=77.21, demo_mode=True
    ),
    LocationSuggestion(
        name="Lucknow",
        state_or_country="Uttar Pradesh, India",
        lat=26.85,
        lon=80.95,
        demo_mode=True,
    ),
    LocationSuggestion(
        name="Kolkata", state_or_country="West Bengal, India", lat=22.57, lon=88.36, demo_mode=True
    ),
    LocationSuggestion(
        name="Gurugram", state_or_country="Haryana, India", lat=28.46, lon=77.03, demo_mode=True
    ),
    LocationSuggestion(
        name="Noida", state_or_country="Uttar Pradesh, India", lat=28.54, lon=77.39, demo_mode=True
    ),
    LocationSuggestion(
        name="Patna", state_or_country="Bihar, India", lat=25.59, lon=85.14, demo_mode=True
    ),
    LocationSuggestion(
        name="Mumbai", state_or_country="Maharashtra, India", lat=19.08, lon=72.88, demo_mode=True
    ),
    LocationSuggestion(
        name="Bengaluru", state_or_country="Karnataka, India", lat=12.97, lon=77.59, demo_mode=True
    ),
]

_DIURNAL_FACTORS: tuple[float, ...] = (
    1.08,
    1.05,
    1.03,
    1.04,
    1.10,
    1.18,
    1.26,
    1.32,
    1.30,
    1.18,
    1.02,
    0.86,
    0.74,
    0.66,
    0.60,
    0.62,
    0.70,
    0.84,
    1.00,
    1.14,
    1.22,
    1.25,
    1.20,
    1.14,
)

_CITY_BASELINES: dict[str, tuple[str, float, float, int, float, float, str]] = {
    "delhi": (
        "Delhi",
        28.61,
        77.21,
        428,
        278.0,
        445.0,
        "Severe winter smog episode (inversion trap). Avoid strenuous outdoor exertion; keep children and sensitive groups indoors with sealed windows or filtration.",
    ),
    "lucknow": (
        "Lucknow",
        26.85,
        80.95,
        336,
        182.0,
        310.0,
        "Very Poor air quality across Indo-Gangetic plain. Shift outdoor errands to 13:00–16:00 and wear a fitted N95 on two-wheelers or transit.",
    ),
    "kolkata": (
        "Kolkata",
        22.57,
        88.36,
        254,
        124.0,
        218.0,
        "Poor air quality with morning haze. Ventilate rooms only during sunny afternoon hours (13:00–16:00) and avoid evening traffic corridors.",
    ),
    "mumbai": (
        "Mumbai",
        19.08,
        72.88,
        158,
        68.0,
        134.0,
        "Moderate coastal air quality. Sensitive individuals should limit prolonged heavy exercise near high-traffic roads during rush hours.",
    ),
    "bengaluru": (
        "Bengaluru",
        12.97,
        77.59,
        88,
        38.0,
        76.0,
        "Satisfactory air quality. Ideal conditions for walking and public transit; avoid localized dust or waste burning.",
    ),
}

_CITY_ALIASES: dict[str, str] = {
    "delhi": "delhi",
    "gurugram": "delhi",
    "noida": "delhi",
    "ghaziabad": "delhi",
    "lucknow": "lucknow",
    "patna": "lucknow",
    "kanpur": "lucknow",
    "varanasi": "lucknow",
    "kolkata": "kolkata",
    "mumbai": "mumbai",
    "bengaluru": "bengaluru",
}


def resolve_closest_demo_city(lat: float, lon: float, requested_city: str | None = None) -> str:
    """Resolve the best matching city profile by name alias or nearest coordinates."""
    if requested_city:
        norm = requested_city.strip().lower()
        for alias, target in _CITY_ALIASES.items():
            if alias in norm:
                return target
    return min(
        _CITY_BASELINES,
        key=lambda k: (lat - _CITY_BASELINES[k][1]) ** 2 + (lon - _CITY_BASELINES[k][2]) ** 2,
    )


def _generate_diurnal_points(
    base_aqi: int, base_pm25: float, base_pm10: float
) -> list[HourlyForecastPoint]:
    """Generate 24 hourly forecast points applying the diurnal winter boundary-layer curve."""
    hourly: list[HourlyForecastPoint] = []
    for hour_idx, mult in enumerate(_DIURNAL_FACTORS):
        h_aqi = min(999, max(15, round(base_aqi * mult)))
        h_cat, _ = classify_naqi(h_aqi)
        hourly.append(
            HourlyForecastPoint(
                hour_label=f"{hour_idx:02d}:00",
                hour_index=hour_idx,
                aqi=h_aqi,
                pm25_ugm3=round(base_pm25 * mult, 1),
                pm10_ugm3=round(base_pm10 * mult, 1),
                category=h_cat,
            )
        )
    return hourly


def summarize_time_window(
    points: list[HourlyForecastPoint],
    start_hour: str,
    end_hour: str,
    summary: str,
) -> TimeWindowRecommendation:
    """Build a TimeWindowRecommendation from a slice of hourly forecast points."""
    return TimeWindowRecommendation(
        start_hour=start_hour,
        end_hour=end_hour,
        average_aqi=round(sum(p.aqi for p in points) / len(points)),
        average_pm25_ugm3=round(sum(p.pm25_ugm3 for p in points) / len(points), 1),
        summary=summary,
    )


def build_demo_snapshot(
    lat: float,
    lon: float,
    city_hint: str | None = None,
) -> AirQualitySnapshot:
    """Construct a complete, deterministic 24-hour AirQualitySnapshot for demo/fallback mode."""
    rounded_lat, rounded_lon = round(lat, 2), round(lon, 2)
    key = resolve_closest_demo_city(rounded_lat, rounded_lon, city_hint)
    city_name, _clat, _clon, base_aqi, base_pm25, base_pm10, advisory = _CITY_BASELINES[key]
    display_city = city_hint.strip() if city_hint and city_hint.strip() else city_name
    cat, icon = classify_naqi(base_aqi)
    hourly = _generate_diurnal_points(base_aqi, base_pm25, base_pm10)
    b_start, b_end, b_from, b_to = BEST_WINDOW_HOURS
    w_start, w_end, w_from, w_to = WORST_WINDOW_HOURS

    return AirQualitySnapshot(
        location=CoarseLocation(city=display_city, lat=rounded_lat, lon=rounded_lon),
        aqi=base_aqi,
        index_type="IND_NAQI",
        category=cat,
        severity_icon=icon,
        dominant_pollutant="pm25",
        pm25_ugm3=base_pm25,
        pm10_ugm3=base_pm10,
        health_advisory=advisory,
        hourly_forecast=hourly,
        best_window=summarize_time_window(
            hourly[b_start:b_end],
            b_from,
            b_to,
            "Lowest PM2.5 window due to afternoon solar heating and deeper atmospheric mixing.",
        ),
        worst_window=summarize_time_window(
            hourly[w_start:w_end],
            w_from,
            w_to,
            "Highest PM2.5 trap due to cold morning thermal inversion and rush-hour emissions.",
        ),
        updated_at_iso=datetime.now(UTC).isoformat(),
        demo_mode=True,
        source_note=f"Saans Winter Smog Reference Dataset ({city_name} CPCB/Google AQ profile — Demo Mode)",
    )
