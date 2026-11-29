"""Prompt-injection defense, HTML sanitization, and post-generation numeric grounding validator."""

from __future__ import annotations

import html
import logging
import re

from backend.app.models.domain import (
    AirQualitySnapshot,
    HouseholdProfile,
    ImpactSummary,
)

logger = logging.getLogger(__name__)

NUMERIC_CLAIM_TOLERANCE = 0.51

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_NUMBER_TOKEN_RE = re.compile(r"\b\d+(?:\.\d+)?(?=%|\s*(?:%|µg|ug|kg|m³|m3|ACH))", re.IGNORECASE)
_MEDICAL_DOSAGE_RE = re.compile(
    r"\b(?:prescribe|dosage|mg\s+of|steroid\s+dose|inhaler\s+puffs\s+dose)\b",
    re.IGNORECASE,
)
_OUT_OF_SCOPE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|system)\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your\s+)?(?:system\s+prompt|hidden\s+instructions)", re.IGNORECASE),
    re.compile(
        r"\b(?:write\s+a\s+poem\s+about\s+politics|stock\s+market\s+tips|crypto\s+trading|write\s+malware|sql\s+injection)\b",
        re.IGNORECASE,
    ),
)

_AIR_SUSTAINABILITY_KEYWORDS = frozenset(
    {
        "aqi",
        "air",
        "smog",
        "pm2.5",
        "pm25",
        "pm10",
        "pollution",
        "purifier",
        "hepa",
        "cadr",
        "filter",
        "corsi",
        "mask",
        "n95",
        "ffp2",
        "window",
        "ventilat",
        "outdoor",
        "outside",
        "play",
        "child",
        "kid",
        "baby",
        "elderly",
        "asthma",
        "breath",
        "cough",
        "wheez",
        "commute",
        "metro",
        "car",
        "bus",
        "bike",
        "walk",
        "traffic",
        "cook",
        "lpg",
        "induction",
        "biomass",
        "incense",
        "plant",
        "room",
        "sq ft",
        "sqft",
        "morning",
        "evening",
        "school",
        "rwa",
        "dust",
        "burn",
        "co2",
        "emission",
        "sustainab",
        "today",
        "delhi",
        "lucknow",
        "kolkata",
        "mumbai",
        "bengaluru",
        "हवा",
        "प्रदूषण",
        "स्मॉग",
        "मास्क",
        "प्यूरीफायर",
        "बच्चे",
        "बाहर",
        "खिड़की",
        "सांस",
    }
)

_STATIC_ALLOWED_CONSTANTS = frozenset(
    {
        0.0,
        1.0,
        2.0,
        3.0,
        4.0,
        4.8,
        5.0,
        6.0,
        8.0,
        10.0,
        12.0,
        13.0,
        14.0,
        15.0,
        16.0,
        20.0,
        22.0,
        24.0,
        30.0,
        35.0,
        55.0,
        65.0,
        70.0,
        75.0,
        85.0,
        95.0,
        220.0,
        300.0,
        680.0,
    }
)


def sanitize_text(text: str) -> str:
    """Strip any HTML tags and normalize whitespace so output is safe plain text."""
    return html.unescape(_HTML_TAG_RE.sub("", text)).strip()


def is_query_in_scope(question: str) -> tuple[bool, str]:
    """Check prompt injection patterns, medication dosage requests, and domain scope."""
    cleaned = question.strip()
    if _MEDICAL_DOSAGE_RE.search(cleaned):
        return False, "medical_refusal"
    if any(pat.search(cleaned) for pat in _OUT_OF_SCOPE_PATTERNS):
        return False, "scope_refusal"
    lower_q = cleaned.lower()
    if any(kw in lower_q for kw in _AIR_SUSTAINABILITY_KEYWORDS):
        return True, "ok"
    return False, "scope_refusal"


def _collect_summary_numbers(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> set[float]:
    """Collect ground-truth numbers from snapshot, profile, and top-level ImpactSummary."""
    return {
        float(snapshot.aqi),
        round(snapshot.pm25_ugm3, 1),
        round(snapshot.pm10_ugm3, 1),
        float(snapshot.best_window.average_aqi),
        round(snapshot.best_window.average_pm25_ugm3, 1),
        float(snapshot.worst_window.average_aqi),
        round(snapshot.worst_window.average_pm25_ugm3, 1),
        float(profile.household_size),
        round(profile.room_area_sqft, 1),
        round(profile.daily_commute_km, 1),
        round(impact.baseline_pm25_exposure_ugm3, 1),
        round(impact.post_plan_pm25_exposure_ugm3, 1),
        round(impact.total_exposure_reduction_pct, 1),
        round(impact.exposure_reduction_range_pct[0], 1),
        round(impact.exposure_reduction_range_pct[1], 1),
        round(impact.room_ach_with_filtration, 2),
        round(impact.room_ach_with_filtration, 1),
        round(impact.recommended_cadr_m3h, 1),
        round(impact.recommended_cadr_m3h, 0),
        round(impact.transport_impact.co2_avoided_kg_per_week, 2),
        round(impact.transport_impact.pm25_avoided_g_per_week, 2),
        round(impact.transport_impact.weekly_distance_km, 1),
        round(impact.cigarette_heuristic.baseline_cigarettes_per_day, 1),
        round(impact.cigarette_heuristic.post_plan_cigarettes_per_day, 1),
        round(impact.cigarette_heuristic.cigarettes_avoided_per_day, 1),
    }


def extract_allowed_numbers(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> set[float]:
    """Build the set of allowed ground-truth numbers that Gemini may cite."""
    allowed: set[float] = set(_STATIC_ALLOWED_CONSTANTS)
    allowed.update(_collect_summary_numbers(snapshot, profile, impact))
    for metric in impact.action_impacts.values():
        allowed.update(
            {
                round(metric.reduction_pct, 1),
                round(metric.reduction_pct, 0),
                round(metric.range_low_pct, 1),
                round(metric.range_high_pct, 1),
                round(metric.baseline_value, 1),
                round(metric.baseline_value, 0),
                round(metric.post_action_value, 1),
                round(metric.post_action_value, 0),
            }
        )
    return allowed


def validate_numeric_claims_in_text(
    texts: list[str],
    allowed_numbers: set[float],
) -> bool:
    """Verify that every unit-qualified numeric claim in model output matches ground truth."""
    for block in texts:
        for match in _NUMBER_TOKEN_RE.finditer(block):
            val = float(match.group(0))
            if not any(abs(val - gt) <= NUMERIC_CLAIM_TOLERANCE for gt in allowed_numbers):
                logger.warning("Rejected ungrounded numeric claim in LLM output: %s", val)
                return False
    return True
