"""Google Air Quality API & Google Geocoding API service with caching, coalescing, and Demo fallback."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from backend.app.config import Settings
from backend.app.models.api import LocationSearchResponse, LocationSuggestion
from backend.app.models.domain import (
    AirQualitySnapshot,
    CoarseLocation,
    HourlyForecastPoint,
    TimeWindowRecommendation,
)
from backend.app.services.cache import AsyncTTLCache
from backend.app.services.http_client import ResilientHttpClient
from backend.app.services.impact_engine import classify_naqi
from backend.app.services.sample_data import DEMO_LOCATIONS, build_demo_snapshot

logger = logging.getLogger(__name__)

GOOGLE_AQ_CURRENT_URL = "https://airquality.googleapis.com/v1/currentConditions:lookup"
GOOGLE_AQ_FORECAST_URL = "https://airquality.googleapis.com/v1/forecast:lookup"
GOOGLE_GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"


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
    raw_indexes = data.get("indexes")
    indexes = (
        [i for i in raw_indexes if isinstance(i, dict)] if isinstance(raw_indexes, list) else []
    )
    chosen = indexes[0] if indexes else {}
    for idx in indexes:
        code_low = str(idx.get("code", "")).lower()
        if "ind" in code_low or "naqi" in code_low:
            chosen = idx
            break
    aqi_val = int(str(chosen.get("aqi", 250)))
    index_code = str(chosen.get("code", "UNIVERSAL_AQI")).upper()
    dominant = str(chosen.get("dominantPollutant", "pm25"))
    return aqi_val, index_code, dominant


def _extract_pollutant_concentrations(
    data: dict[str, object],
    aqi_val: int,
) -> tuple[float, float]:
    """Extract (pm25_ugm3, pm10_ugm3) from Google Air Quality response payload."""
    pm25_val = round(aqi_val * 0.62, 1)
    pm10_val = round(aqi_val * 1.05, 1)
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
    demo_ref: AirQualitySnapshot,
    ratio: float,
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


def _build_window_summary(
    points: list[HourlyForecastPoint],
    start_hour: str,
    end_hour: str,
    summary_text: str,
) -> TimeWindowRecommendation:
    """Compute average AQI and PM2.5 across a time window slice."""
    return TimeWindowRecommendation(
        start_hour=start_hour,
        end_hour=end_hour,
        average_aqi=round(sum(p.aqi for p in points) / len(points)),
        average_pm25_ugm3=round(sum(p.pm25_ugm3 for p in points) / len(points), 1),
        summary=summary_text,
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

        local_matches = _match_local_locations(cleaned)
        fallback = local_matches if local_matches else DEMO_LOCATIONS[:3]
        if not self._maps_key:
            return LocationSearchResponse(results=fallback, demo_mode=True)

        try:
            payload = await self._http.request_json(
                "GET",
                GOOGLE_GEOCODE_URL,
                params={"address": cleaned, "region": "in", "key": self._maps_key},
            )
            raw_items = payload.get("results")
            items = (
                [i for i in raw_items if isinstance(i, dict)] if isinstance(raw_items, list) else []
            )
            suggestions = [_parse_geocode_item(item, cleaned) for item in items[:5]]
            if suggestions:
                return LocationSearchResponse(results=suggestions, demo_mode=False)
        except Exception as exc:
            logger.warning(
                "Geocoding API failed, falling back to demo cities: %s", type(exc).__name__
            )

        return LocationSearchResponse(results=fallback, demo_mode=True)

    async def get_air_snapshot(
        self,
        lat: float,
        lon: float,
        city_hint: str | None = None,
    ) -> tuple[AirQualitySnapshot, str]:
        """Get cached or live AirQualitySnapshot keyed by 2-decimal rounded coordinates (~1.1 km)."""
        r_lat = round(float(lat), 2)
        r_lon = round(float(lon), 2)
        city_key = (city_hint or "").strip().lower()
        cache_key = f"air:{r_lat:.2f}:{r_lon:.2f}:{city_key}"

        async def _compute() -> AirQualitySnapshot:
            if not self._aq_key:
                return build_demo_snapshot(r_lat, r_lon, city_hint)
            try:
                return await self._fetch_google_air_quality(r_lat, r_lon, city_hint)
            except Exception as exc:
                logger.warning(
                    "Google Air Quality API unavailable (%s); returning resilient demo snapshot",
                    type(exc).__name__,
                )
                return build_demo_snapshot(r_lat, r_lon, city_hint)

        return await self._cache.get_or_compute(cache_key, _compute)

    async def _fetch_google_air_quality(
        self,
        r_lat: float,
        r_lon: float,
        city_hint: str | None,
    ) -> AirQualitySnapshot:
        """Query Google Air Quality API currentConditions:lookup and parse pollutants & NAQI."""
        body: dict[str, object] = {
            "location": {"latitude": r_lat, "longitude": r_lon},
            "extraComputations": [
                "HEALTH_RECOMMENDATIONS",
                "DOMINANT_POLLUTANT_CONCENTRATION",
                "POLLUTANT_CONCENTRATION",
                "LOCAL_AQI",
            ],
            "languageCode": "en",
        }
        data = await self._http.request_json(
            "POST",
            GOOGLE_AQ_CURRENT_URL,
            params={"key": self._aq_key},
            json_body=body,
        )
        aqi_val, index_code, dominant = _extract_aq_index(data)
        pm25_val, pm10_val = _extract_pollutant_concentrations(data, aqi_val)
        recs = data.get("healthRecommendations")
        health_rec = (
            str(recs.get("generalPopulation", ""))
            if isinstance(recs, dict) and recs.get("generalPopulation")
            else "Follow indoor filtration and off-peak outdoor timing guidance today."
        )

        demo_ref = build_demo_snapshot(r_lat, r_lon, city_hint)
        ratio = pm25_val / max(1.0, demo_ref.pm25_ugm3)
        hourly = _scale_diurnal_hourly_forecast(demo_ref, ratio)
        cat, icon = classify_naqi(aqi_val)

        return AirQualitySnapshot(
            location=CoarseLocation(
                city=(city_hint or demo_ref.location.city).strip(),
                lat=r_lat,
                lon=r_lon,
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
            best_window=_build_window_summary(
                hourly[13:16], "13:00", "16:00", demo_ref.best_window.summary
            ),
            worst_window=_build_window_summary(
                hourly[6:10], "06:00", "10:00", demo_ref.worst_window.summary
            ),
            updated_at_iso=datetime.now(UTC).isoformat(),
            demo_mode=False,
            source_note="Live Google Air Quality API",
        )
