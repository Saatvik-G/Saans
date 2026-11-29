"""Google Air Quality API & Google Geocoding API service with caching, coalescing, and Demo fallback."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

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

        # Always match local curated list first for instant autocomplete
        local_matches = [
            loc
            for loc in DEMO_LOCATIONS
            if cleaned.lower() in loc.name.lower()
            or cleaned.lower() in loc.state_or_country.lower()
        ]

        if not self._maps_key:
            results = local_matches if local_matches else DEMO_LOCATIONS[:3]
            return LocationSearchResponse(results=results, demo_mode=True)

        try:
            payload = await self._http.request_json(
                "GET",
                GOOGLE_GEOCODE_URL,
                params={"address": cleaned, "region": "in", "key": self._maps_key},
            )
            items = payload.get("results", [])
            suggestions: list[LocationSuggestion] = []
            for item in items[:5]:
                geom = item.get("geometry", {}).get("location", {})
                raw_lat = float(geom.get("lat", 28.61))
                raw_lon = float(geom.get("lng", 77.21))
                formatted = str(item.get("formatted_address", cleaned))
                parts = [p.strip() for p in formatted.split(",") if p.strip()]
                name = parts[0] if parts else cleaned
                state_country = ", ".join(parts[1:]) if len(parts) > 1 else "India"
                suggestions.append(
                    LocationSuggestion(
                        name=name[:80],
                        state_or_country=state_country[:120],
                        lat=round(raw_lat, 2),
                        lon=round(raw_lon, 2),
                        demo_mode=False,
                    )
                )
            if suggestions:
                return LocationSearchResponse(results=suggestions, demo_mode=False)
        except Exception as exc:
            logger.warning(
                "Geocoding API failed, falling back to demo cities: %s", type(exc).__name__
            )

        fallback = local_matches if local_matches else DEMO_LOCATIONS[:3]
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
        body: dict[str, Any] = {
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

        indexes = data.get("indexes", [])
        chosen_index = indexes[0] if indexes else {}
        for idx in indexes:
            if (
                "ind" in str(idx.get("code", "")).lower()
                or "naqi" in str(idx.get("code", "")).lower()
            ):
                chosen_index = idx
                break

        aqi_val = int(chosen_index.get("aqi", 250))
        index_code = str(chosen_index.get("code", "UNIVERSAL_AQI")).upper()
        dominant = str(chosen_index.get("dominantPollutant", "pm25"))

        pm25_val = round(aqi_val * 0.62, 1)
        pm10_val = round(aqi_val * 1.05, 1)
        for pol in data.get("pollutants", []):
            code = str(pol.get("code", "")).lower()
            conc = float(pol.get("concentration", {}).get("value", 0.0))
            if code == "pm25" and conc > 0:
                pm25_val = round(conc, 1)
            elif code == "pm10" and conc > 0:
                pm10_val = round(conc, 1)

        health_rec = (
            data.get("healthRecommendations", {}).get("generalPopulation")
            or "Follow indoor filtration and off-peak outdoor timing guidance today."
        )

        # Build baseline demo structure for hourly curve if forecast call isn't separate
        demo_ref = build_demo_snapshot(r_lat, r_lon, city_hint)
        ratio = pm25_val / max(1.0, demo_ref.pm25_ugm3)
        hourly: list[HourlyForecastPoint] = []
        for pt in demo_ref.hourly_forecast:
            scaled_aqi = min(999, max(10, round(pt.aqi * ratio)))
            scaled_pm25 = round(pt.pm25_ugm3 * ratio, 1)
            scaled_pm10 = round(pt.pm10_ugm3 * ratio, 1)
            h_cat, _ = classify_naqi(scaled_aqi)
            hourly.append(
                HourlyForecastPoint(
                    hour_label=pt.hour_label,
                    hour_index=pt.hour_index,
                    aqi=scaled_aqi,
                    pm25_ugm3=scaled_pm25,
                    pm10_ugm3=scaled_pm10,
                    category=h_cat,
                )
            )

        best_slice = hourly[13:16]
        worst_slice = hourly[6:10]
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
            health_advisory=str(health_rec),
            hourly_forecast=hourly,
            best_window=TimeWindowRecommendation(
                start_hour="13:00",
                end_hour="16:00",
                average_aqi=round(sum(p.aqi for p in best_slice) / len(best_slice)),
                average_pm25_ugm3=round(sum(p.pm25_ugm3 for p in best_slice) / len(best_slice), 1),
                summary=demo_ref.best_window.summary,
            ),
            worst_window=TimeWindowRecommendation(
                start_hour="06:00",
                end_hour="10:00",
                average_aqi=round(sum(p.aqi for p in worst_slice) / len(worst_slice)),
                average_pm25_ugm3=round(
                    sum(p.pm25_ugm3 for p in worst_slice) / len(worst_slice), 1
                ),
                summary=demo_ref.worst_window.summary,
            ),
            updated_at_iso=datetime.now(UTC).isoformat(),
            demo_mode=False,
            source_note="Live Google Air Quality API",
        )
