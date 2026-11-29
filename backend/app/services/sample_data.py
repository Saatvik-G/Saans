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

DEMO_LOCATIONS: list[LocationSuggestion] = [
    LocationSuggestion(
        name="Delhi",
        state_or_country="NCT of Delhi, India",
        lat=28.61,
        lon=77.21,
        demo_mode=True,
    ),
    LocationSuggestion(
        name="Lucknow",
        state_or_country="Uttar Pradesh, India",
        lat=26.85,
        lon=80.95,
        demo_mode=True,
    ),
    LocationSuggestion(
        name="Kolkata",
        state_or_country="West Bengal, India",
        lat=22.57,
        lon=88.36,
        demo_mode=True,
    ),
    LocationSuggestion(
        name="Gurugram",
        state_or_country="Haryana, India",
        lat=28.46,
        lon=77.03,
        demo_mode=True,
    ),
    LocationSuggestion(
        name="Noida",
        state_or_country="Uttar Pradesh, India",
        lat=28.54,
        lon=77.39,
        demo_mode=True,
    ),
    LocationSuggestion(
        name="Patna",
        state_or_country="Bihar, India",
        lat=25.59,
        lon=85.14,
        demo_mode=True,
    ),
    LocationSuggestion(
        name="Mumbai",
        state_or_country="Maharashtra, India",
        lat=19.08,
        lon=72.88,
        demo_mode=True,
    ),
    LocationSuggestion(
        name="Bengaluru",
        state_or_country="Karnataka, India",
        lat=12.97,
        lon=77.59,
        demo_mode=True,
    ),
]

# Diurnal multiplier shape across 24 hours (00:00 to 23:00)
_DIURNAL_FACTORS: list[float] = [
    1.08,  # 00:00
    1.05,  # 01:00
    1.03,  # 02:00
    1.04,  # 03:00
    1.10,  # 04:00
    1.18,  # 05:00
    1.26,  # 06:00
    1.32,  # 07:00 (Morning peak)
    1.30,  # 08:00
    1.18,  # 09:00
    1.02,  # 10:00
    0.86,  # 11:00
    0.74,  # 12:00
    0.66,  # 13:00
    0.60,  # 14:00 (Afternoon solar dispersion minimum)
    0.62,  # 15:00
    0.70,  # 16:00
    0.84,  # 17:00
    1.00,  # 18:00
    1.14,  # 19:00
    1.22,  # 20:00
    1.25,  # 21:00 (Night inversion buildup)
    1.20,  # 22:00
    1.14,  # 23:00
]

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


def resolve_closest_demo_city(lat: float, lon: float, requested_city: str | None = None) -> str:
    """Resolve the best matching city profile by name or nearest coordinates."""
    if requested_city:
        norm = requested_city.strip().lower()
        for key in _CITY_BASELINES:
            if key in norm:
                return key
        if "gurugram" in norm or "noida" in norm or "ghaziabad" in norm:
            return "delhi"
        if "patna" in norm or "kanpur" in norm or "varanasi" in norm:
            return "lucknow"

    # Nearest by Euclidean distance on coarse lat/lon
    best_key = "delhi"
    best_dist = float("inf")
    for key, (_name, c_lat, c_lon, *_rest) in _CITY_BASELINES.items():
        dist = (lat - c_lat) ** 2 + (lon - c_lon) ** 2
        if dist < best_dist:
            best_dist = dist
            best_key = key
    return best_key


def build_demo_snapshot(
    lat: float,
    lon: float,
    city_hint: str | None = None,
) -> AirQualitySnapshot:
    """Construct a complete, deterministic 24-hour AirQualitySnapshot for demo/fallback mode."""
    rounded_lat = round(lat, 2)
    rounded_lon = round(lon, 2)
    key = resolve_closest_demo_city(rounded_lat, rounded_lon, city_hint)
    city_name, _clat, _clon, base_aqi, base_pm25, base_pm10, advisory = _CITY_BASELINES[key]

    display_city = city_hint.strip() if city_hint and city_hint.strip() else city_name
    cat, icon = classify_naqi(base_aqi)

    hourly: list[HourlyForecastPoint] = []
    for hour_idx, mult in enumerate(_DIURNAL_FACTORS):
        h_aqi = min(999, max(15, round(base_aqi * mult)))
        h_pm25 = round(base_pm25 * mult, 1)
        h_pm10 = round(base_pm10 * mult, 1)
        h_cat, _h_icon = classify_naqi(h_aqi)
        hourly.append(
            HourlyForecastPoint(
                hour_label=f"{hour_idx:02d}:00",
                hour_index=hour_idx,
                aqi=h_aqi,
                pm25_ugm3=h_pm25,
                pm10_ugm3=h_pm10,
                category=h_cat,
            )
        )

    best_slice = hourly[13:16]  # 13:00 to 16:00
    worst_slice = hourly[6:10]  # 06:00 to 10:00

    best_window = TimeWindowRecommendation(
        start_hour="13:00",
        end_hour="16:00",
        average_aqi=round(sum(p.aqi for p in best_slice) / len(best_slice)),
        average_pm25_ugm3=round(sum(p.pm25_ugm3 for p in best_slice) / len(best_slice), 1),
        summary="Lowest PM2.5 window due to afternoon solar heating and deeper atmospheric mixing.",
    )
    worst_window = TimeWindowRecommendation(
        start_hour="06:00",
        end_hour="10:00",
        average_aqi=round(sum(p.aqi for p in worst_slice) / len(worst_slice)),
        average_pm25_ugm3=round(sum(p.pm25_ugm3 for p in worst_slice) / len(worst_slice), 1),
        summary="Highest PM2.5 trap due to cold morning thermal inversion and rush-hour emissions.",
    )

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
        best_window=best_window,
        worst_window=worst_window,
        updated_at_iso=datetime.now(UTC).isoformat(),
        demo_mode=True,
        source_note=f"Saans Winter Smog Reference Dataset ({city_name} CPCB/Google AQ profile — Demo Mode)",
    )
