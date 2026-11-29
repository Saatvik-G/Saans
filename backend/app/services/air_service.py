"""Google Air Quality API & Google Geocoding API service with caching, coalescing, and Demo fallback."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from backend.app.config import Settings
from backend.app.models.api import LocationSearchResponse, LocationSuggestion
from backend.app.models.domain import AirQualitySnapshot, CoarseLocation, HourlyForecastPoint
from backend.app.services.cache import AsyncTTLCache
from backend.app.services.http_client import ResilientHttpClient
from backend.app.services.impact_engine import classify_naqi
from backend.app.services.sample_data import (
    BEST_WINDOW_HOURS,
    DEMO_LOCATIONS,
    WORST_WINDOW_HOURS,
    build_demo_snapshot,
    summarize_time_window,
)

logger = logging.getLogger(__name__)

GOOGLE_AQ_CURRENT_URL = "https://airquality.googleapis.com/v1/currentConditions:lookup"
GOOGLE_GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
_AQ_EXTRA_COMPUTATIONS = [
    "HEALTH_RECOMMENDATIONS",
    "DOMINANT_POLLUTANT_CONCENTRATION",
    "POLLUTANT_CONCENTRATION",
    "LOCAL_AQI",
]
_DEFAULT_HEALTH_ADVISORY = "Follow indoor filtration and off-peak outdoor timing guidance today."


def _match_local_locations(cleaned_query: str) -> list[LocationSuggestion]:
    """Filter built-in curated Indian cities matching the user's search prefix."""
    q_low = cleaned_query.lower()
    return [
        loc
        for loc in DEMO_LOCATIONS
        if q_low in loc.name.lower() or q_low in loc.state_or_country.lower()
    ]


def _parse_geocode_item(item: dict[str, object], fallback_name: str) -> LocationSuggestion:
    """Parse a single Google Geocoding API result entry into a coarse 2-decimal LocationSuggestion."""
    geom = item.get("geometry")
    loc_dict = geom.get("location", {}) if isinstance(geom, dict) else {}
    raw_lat = float(loc_dict.get("lat", 28.61)) if isinstance(loc_dict, dict) else 28.61
    raw_lon = float(loc_dict.get("lng", 77.21)) if isinstance(loc_dict, dict) else 77.21
    formatted = str(item.get("formatted_address", fallback_name))
    parts = [p.strip() for p in formatted.split(",") if p.strip()]
    name = parts[0] if parts else fallback_name
    state_country = ", ".join(parts[1:]) if len(parts) > 1 else "India"
    return LocationSuggestion(
        name=name[:80],
        state_or_country=state_country[:120],
        lat=round(raw_lat, 2),
        lon=round(raw_lon, 2),
        demo_mode=False,
    )


def _extract_aq_index(data: dict[str, object]) -> tuple[int, str, str]:
    """Extract (aqi, index_code, dominant_pollutant) preferring India NAQI when available."""
    raw = data.get("indexes")
    indexes = [i for i in raw if isinstance(i, dict)] if isinstance(raw, list) else []
    chosen = indexes[0] if indexes else {}
    for idx in indexes:
        code_low = str(idx.get("code", "")).lower()
        if "ind" in code_low or "naqi" in code_low:
            chosen = idx
            break
    return (
        int(str(chosen.get("aqi", 250))),
        str(chosen.get("code", "UNIVERSAL_AQI")).upper(),
        str(chosen.get("dominantPollutant", "pm25")),
    )


def _extract_pollutant_concentrations(
    data: dict[str, object], aqi_val: int
) -> tuple[float, float]:
    """Extract (pm25_ugm3, pm10_ugm3) from Google Air Quality response payload."""
    pm25_val, pm10_val = round(aqi_val * 0.62, 1), round(aqi_val * 1.05, 1)
    raw_pols = data.get("pollutants")
    if not isinstance(raw_pols, list):
        return pm25_val, pm10_val
    for pol in raw_pols:
        if not isinstance(pol, dict):
            continue
        code = str(pol.get("code", "")).lower()
        conc_obj = pol.get("concentration")
        conc = float(str(conc_obj.get("value", 0.0))) if isinstance(conc_obj, dict) else 0.0
        if code == "pm25" and conc > 0:
            pm25_val = round(conc, 1)
        elif code == "pm10" and conc > 0:
            pm10_val = round(conc, 1)
    return pm25_val, pm10_val


def _scale_diurnal_hourly_forecast(
    demo_ref: AirQualitySnapshot, ratio: float
) -> list[HourlyForecastPoint]:
    """Scale the 24-hour diurnal boundary-layer profile by the observed PM2.5 ratio."""
    hourly: list[HourlyForecastPoint] = []
    for pt in demo_ref.hourly_forecast:
        scaled_aqi = min(999, max(10, round(pt.aqi * ratio)))
        h_cat, _ = classify_naqi(scaled_aqi)
        hourly.append(
            HourlyForecastPoint(
                hour_label=pt.hour_label,
                hour_index=pt.hour_index,
                aqi=scaled_aqi,
                pm25_ugm3=round(pt.pm25_ugm3 * ratio, 1),
                pm10_ugm3=round(pt.pm10_ugm3 * ratio, 1),
                category=h_cat,
            )
        )
    return hourly


def _build_live_snapshot(
    data: dict[str, object], r_lat: float, r_lon: float, city_hint: str | None
) -> AirQualitySnapshot:
    """Assemble a normalized live AirQualitySnapshot from a Google Air Quality API payload."""
    aqi_val, index_code, dominant = _extract_aq_index(data)
    pm25_val, pm10_val = _extract_pollutant_concentrations(data, aqi_val)
    recs = data.get("healthRecommendations")
    health_rec = (
        str(recs.get("generalPopulation", ""))
        if isinstance(recs, dict) and recs.get("generalPopulation")
        else _DEFAULT_HEALTH_ADVISORY
    )
    demo_ref = build_demo_snapshot(r_lat, r_lon, city_hint)
    hourly = _scale_diurnal_hourly_forecast(demo_ref, pm25_val / max(1.0, demo_ref.pm25_ugm3))
    cat, icon = classify_naqi(aqi_val)
    b_start, b_end, b_from, b_to = BEST_WINDOW_HOURS
    w_start, w_end, w_from, w_to = WORST_WINDOW_HOURS
    return AirQualitySnapshot(
        location=CoarseLocation(
            city=(city_hint or demo_ref.location.city).strip(), lat=r_lat, lon=r_lon
        ),
        aqi=aqi_val,
        index_type=index_code,
        category=cat,
        severity_icon=icon,
        dominant_pollutant=dominant,
        pm25_ugm3=pm25_val,
        pm10_ugm3=pm10_val,
        health_advisory=health_rec,
        hourly_forecast=hourly,
        best_window=summarize_time_window(
            hourly[b_start:b_end], b_from, b_to, demo_ref.best_window.summary
        ),
        worst_window=summarize_time_window(
            hourly[w_start:w_end], w_from, w_to, demo_ref.worst_window.summary
        ),
        updated_at_iso=datetime.now(UTC).isoformat(),
        demo_mode=False,
        source_note="Live Google Air Quality API",
    )


class AirQualityService:
    """Fetches and normalizes live air quality and location geocoding with 15-min TTL caching."""

    def __init__(
        self,
        settings: Settings,
        http_client: ResilientHttpClient,
        cache: AsyncTTLCache[AirQualitySnapshot],
    ) -> None:
        self._settings = settings
        self._http = http_client
        self._cache = cache

    @property
    def _aq_key(self) -> str:
        return self._settings.google_air_quality_api_key or self._settings.google_maps_api_key

    @property
    def _maps_key(self) -> str:
        return self._settings.google_maps_api_key or self._settings.google_air_quality_api_key

    async def search_locations(self, query: str) -> LocationSearchResponse:
        """Search locations via Google Geocoding API or fallback to built-in Indian cities."""
        cleaned = query.strip()
        if not cleaned:
            return LocationSearchResponse(results=DEMO_LOCATIONS[:5], demo_mode=True)
        fallback = _match_local_locations(cleaned) or DEMO_LOCATIONS[:3]
        if not self._maps_key:
            return LocationSearchResponse(results=fallback, demo_mode=True)
        try:
            payload = await self._http.request_json(
                "GET",
                GOOGLE_GEOCODE_URL,
                params={"address": cleaned, "region": "in", "key": self._maps_key},
            )
            raw = payload.get("results")
            items = [i for i in raw if isinstance(i, dict)] if isinstance(raw, list) else []
            suggestions = [_parse_geocode_item(item, cleaned) for item in items[:5]]
            if suggestions:
                return LocationSearchResponse(results=suggestions, demo_mode=False)
        except Exception as exc:
            logger.warning(
                "Geocoding API failed, falling back to demo cities: %s", type(exc).__name__
            )
        return LocationSearchResponse(results=fallback, demo_mode=True)

    async def get_air_snapshot(
        self, lat: float, lon: float, city_hint: str | None = None
    ) -> tuple[AirQualitySnapshot, str]:
        """Get cached or live AirQualitySnapshot keyed by 2-decimal rounded coordinates (~1.1 km)."""
        r_lat, r_lon = round(float(lat), 2), round(float(lon), 2)
        cache_key = f"air:{r_lat:.2f}:{r_lon:.2f}:{(city_hint or '').strip().lower()}"

        async def _compute() -> AirQualitySnapshot:
            if not self._aq_key:
                return build_demo_snapshot(r_lat, r_lon, city_hint)
            try:
                return await self._fetch_google_air_quality(r_lat, r_lon, city_hint)
            except Exception as exc:
                logger.warning("Google Air Quality API unavailable (%s)", type(exc).__name__)
                return build_demo_snapshot(r_lat, r_lon, city_hint)

        return await self._cache.get_or_compute(cache_key, _compute)

    async def _fetch_google_air_quality(
        self, r_lat: float, r_lon: float, city_hint: str | None
    ) -> AirQualitySnapshot:
        """Query Google Air Quality API currentConditions:lookup and build normalized snapshot."""
        body: dict[str, object] = {
            "location": {"latitude": r_lat, "longitude": r_lon},
            "extraComputations": _AQ_EXTRA_COMPUTATIONS,
            "languageCode": "en",
        }
        data = await self._http.request_json(
            "POST", GOOGLE_AQ_CURRENT_URL, params={"key": self._aq_key}, json_body=body
        )
        return _build_live_snapshot(data, r_lat, r_lon, city_hint)
