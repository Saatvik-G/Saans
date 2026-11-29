"""Prompt-injection defense, numeric grounding validator, and deterministic Q&A responder."""

from __future__ import annotations

import html
import logging
import re

from backend.app.models.domain import (
    AirQualitySnapshot,
    HouseholdProfile,
    ImpactSummary,
    SupportedLanguage,
)

logger = logging.getLogger(__name__)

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


def extract_allowed_numbers(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> set[float]:
    """Build the set of allowed ground-truth numbers that Gemini may cite."""
    allowed: set[float] = set(_STATIC_ALLOWED_CONSTANTS)
    allowed.update(
        {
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
    )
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
            if not any(abs(val - gt) <= 0.51 for gt in allowed_numbers):
                logger.warning("Rejected ungrounded numeric claim in LLM output: %s", val)
                return False
    return True


def build_refusal_message(reason: str, language: SupportedLanguage) -> str:
    """Build localized refusal message for medical-dosage or out-of-scope queries."""
    if reason == "medical_refusal":
        if language == SupportedLanguage.HI:
            return (
                "मैं दवाओं की खुराक, इनहेलर प्रिस्क्रिप्शन या चिकित्सा निदान की सलाह नहीं दे सकता। "
                "कृपया किसी योग्य चिकित्सक से परामर्श लें, और आपातकालीन लक्षणों (जैसे सांस फूलना या सीने में दर्द) के लिए तुरंत 112/108 पर संपर्क करें।"
            )
        return (
            "I cannot prescribe medications, recommend drug dosages, or provide medical diagnoses. "
            "Please consult a qualified physician for medical treatment, and seek immediate care (call 112/108) if anyone experiences severe shortness of breath or chest tightness."
        )
    if language == SupportedLanguage.HI:
        return (
            "मैं केवल वायु गुणवत्ता (AQI), स्मॉग से बचाव, इनडोर एयर फ़िल्ट्रेशन और कम-उत्सर्जन जीवनशैली से जुड़े प्रश्नों में सहायता कर सकता हूँ। "
            "कृपया आज के AQI, बाहर जाने के सुरक्षित समय, मास्क या प्यूरीफायर के बारे में पूछें।"
        )
    return (
        "I can only help with questions about air quality (AQI), smog protection, indoor air filtration, and sustainable low-emission routines. "
        "Feel free to ask about safe outdoor hours, purifier sizing (CADR), N95 masks, or today's forecast!"
    )


def _answer_hindi_query(
    q_low: str,
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> str:
    """Return grounded Hindi answer for outdoor, filtration, or general queries."""
    best = f"{snapshot.best_window.start_hour}–{snapshot.best_window.end_hour}"
    worst = f"{snapshot.worst_window.start_hour}–{snapshot.worst_window.end_hour}"
    if any(k in q_low for k in ("बच्चे", "child", "kid", "play", "बाहर", "outside", "walk")):
        red = impact.action_impacts["shift_outdoor_window"].reduction_pct
        return (
            f"{snapshot.location.city} में आज AQI {snapshot.aqi} ({snapshot.category.value}, PM2.5: {snapshot.pm25_ugm3} µg/m³) है। "
            f"सुबह {worst} के दौरान बच्चों और संवेदनशील सदस्यों को बाहर न भेजें। यदि आवश्यक हो, तो दोपहर {best} सबसे कम प्रदूषण वाला समय है "
            f"(औसत PM2.5 {snapshot.best_window.average_pm25_ugm3} µg/m³, {red}% कम एक्सपोज़र)।"
        )
    if any(k in q_low for k in ("प्यूरीफायर", "purifier", "cadr", "room", "sq ft", "फ़िल्टर", "plant")):
        red = impact.action_impacts["indoor_air_filtration"].reduction_pct
        return (
            f"आपके {round(profile.room_area_sqft)} sq ft कमरे में 4.8 Air Changes/Hour (ACH) पाने के लिए कम से कम "
            f"{impact.recommended_cadr_m3h} m³/h CADR वाला HEPA प्यूरीफायर चुनें। कम बजट (₹1,500–₹2,400) में आप बॉक्स-फैन के साथ "
            f"MERV-13 फ़िल्टर (DIY Corsi-Rosenthal बॉक्स) लगा सकते हैं जो इनडोर PM2.5 को {red}% घटाता है। ध्यान दें: इनडोर पौधे PM2.5 स्मॉग को साफ नहीं करते।"
        )
    win_red = impact.action_impacts["window_sealing_and_wet_mop"].reduction_pct
    return (
        f"{snapshot.location.city} में आज AQI {snapshot.aqi} ({snapshot.category.value}) है। "
        f"शीर्ष 3 कदम: (1) सुबह {worst} खिड़कियां बंद रखें और गीला पोछा लगाएं ({win_red}% कमी), "
        f"(2) बाहर निकलते समय फिटेड N95 मास्क पहनें (65%–85% सुरक्षा), और (3) बाहरी काम दोपहर {best} में करें। "
        f"इससे आपका दैनिक PM2.5 एक्सपोज़र {impact.baseline_pm25_exposure_ugm3} से घटकर {impact.post_plan_pm25_exposure_ugm3} µg/m³ रह जाता है।"
    )


def _answer_english_query(
    q_low: str,
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> str:
    """Return grounded English answer for outdoor, purifier/CADR, mask, or general queries."""
    best = f"{snapshot.best_window.start_hour}–{snapshot.best_window.end_hour}"
    worst = f"{snapshot.worst_window.start_hour}–{snapshot.worst_window.end_hour}"
    if any(
        k in q_low for k in ("child", "kid", "3-year", "baby", "play", "outside", "outdoor", "walk")
    ):
        verdict = (
            "Keep outdoor play brief and non-strenuous, or move active play indoors today."
            if snapshot.aqi >= 201
            else "Outdoor play is safest during the afternoon dispersion window."
        )
        red = impact.action_impacts["shift_outdoor_window"].reduction_pct
        return (
            f"In {snapshot.location.city}, current AQI is {snapshot.aqi} ({snapshot.category.value}, PM2.5 {snapshot.pm25_ugm3} µg/m³). "
            f"{verdict} Avoid the morning smog peak ({worst}, {snapshot.worst_window.average_pm25_ugm3} µg/m³). "
            f"If going out, use the lowest-PM2.5 window from {snapshot.best_window.start_hour} to {snapshot.best_window.end_hour} "
            f"({snapshot.best_window.average_pm25_ugm3} µg/m³, a {red}% exposure reduction). (General wellness guidance, not medical advice.)"
        )
    if any(
        k in q_low
        for k in ("purifier", "cadr", "room", "sq ft", "sqft", "filter", "corsi", "plant")
    ):
        sqft_match = re.search(r"\b(\d{2,4})\s*(?:sq\s*ft|sqft)\b", q_low)
        target_sqft = float(sqft_match.group(1)) if sqft_match else profile.room_area_sqft
        custom_cadr = round(target_sqft * 0.092903 * 2.9 * 4.8, 1)
        m_filt = impact.action_impacts["indoor_air_filtration"]
        return (
            f"For a {round(target_sqft)} sq ft room (2.9 m ceiling), aim for a Clean Air Delivery Rate (CADR) of at least "
            f"{custom_cadr} m³/h to achieve 4.8 air changes per hour (ACH). Under your current profile ({round(profile.room_area_sqft)} sq ft), "
            f"running filtration with closed windows cuts indoor PM2.5 by {m_filt.reduction_pct}% (from {m_filt.baseline_value} to {m_filt.post_action_value} µg/m³). "
            f"On a low budget (<₹2,400), a DIY box-fan + MERV-13/HEPA shroud delivers ~220 m³/h CADR. Remember: indoor plants do NOT filter PM2.5."
        )
    if any(k in q_low for k in ("mask", "n95", "ffp2", "cloth", "surgical")):
        m_mask = impact.action_impacts["wear_n95_respirator"]
        return (
            f"A well-fitted N95 or FFP2 respirator reduces inhaled PM2.5 by {m_mask.reduction_pct}% "
            f"(conservative real-world range {m_mask.range_low_pct}%–{m_mask.range_high_pct}% accounting for face-seal leakage), "
            f"lowering your outdoor inhaled concentration from {m_mask.baseline_value} to {m_mask.post_action_value} µg/m³. "
            "Choose dual head-straps and mold the nose clip; cloth and surgical masks leak most fine aerosols."
        )
    return (
        f"For {snapshot.location.city} today (AQI {snapshot.aqi} — {snapshot.category.value}, PM2.5 {snapshot.pm25_ugm3} µg/m³): "
        f"1) Keep windows closed during the {worst} peak and wet-mop floors ({impact.action_impacts['window_sealing_and_wet_mop'].reduction_pct}% indoor infiltration cut). "
        f"2) Shift outdoor tasks to {best} ({impact.action_impacts['shift_outdoor_window'].reduction_pct}% lower ambient PM2.5). "
        f"3) Wear a fitted N95 on transit and run bedroom filtration ({impact.recommended_cadr_m3h} m³/h recommended CADR). "
        f"Combined, this drops your 24h personal PM2.5 exposure from {impact.baseline_pm25_exposure_ugm3} to {impact.post_plan_pm25_exposure_ugm3} µg/m³ ({impact.total_exposure_reduction_pct}% reduction)."
    )


def build_grounded_deterministic_answer(
    question: str,
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
    language: SupportedLanguage,
) -> str:
    """Dispatch deterministic Q&A answer by language."""
    q_low = question.lower()
    if language == SupportedLanguage.HI:
        return _answer_hindi_query(q_low, snapshot, profile, impact)
    return _answer_english_query(q_low, snapshot, profile, impact)
