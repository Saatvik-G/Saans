"""Localized deterministic Q&A responder and refusal messages for Ask Saans."""

from __future__ import annotations

import re

from backend.app.constants import DEFAULT_ROOM_HEIGHT_M, SQFT_TO_SQM
from backend.app.models.domain import (
    AirQualitySnapshot,
    HouseholdProfile,
    ImpactSummary,
    SupportedLanguage,
)
from backend.app.services.grounding_validator import (
    extract_allowed_numbers,
    is_query_in_scope,
    sanitize_text,
    validate_numeric_claims_in_text,
)

__all__ = [
    "build_grounded_deterministic_answer",
    "build_refusal_message",
    "extract_allowed_numbers",
    "is_query_in_scope",
    "sanitize_text",
    "validate_numeric_claims_in_text",
]

TARGET_ROOM_ACH = 4.8
AQI_MODERATE_OUTDOOR_THRESHOLD = 201
_SQFT_QUERY_RE = re.compile(r"\b(\d{2,4})\s*(?:sq\s*ft|sqft)\b")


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
    if any(
        k in q_low for k in ("प्यूरीफायर", "purifier", "cadr", "room", "sq ft", "फ़िल्टर", "plant")
    ):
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


def _format_english_filtration_answer(
    q_low: str,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> str:
    """Format English room CADR sizing and DIY Corsi-Rosenthal filtration response."""
    sqft_match = _SQFT_QUERY_RE.search(q_low)
    target_sqft = float(sqft_match.group(1)) if sqft_match else profile.room_area_sqft
    custom_cadr = round(target_sqft * SQFT_TO_SQM * DEFAULT_ROOM_HEIGHT_M * TARGET_ROOM_ACH, 1)
    m_filt = impact.action_impacts["indoor_air_filtration"]
    return (
        f"For a {round(target_sqft)} sq ft room ({DEFAULT_ROOM_HEIGHT_M} m ceiling), aim for a Clean Air Delivery Rate (CADR) of at least "
        f"{custom_cadr} m³/h to achieve {TARGET_ROOM_ACH} air changes per hour (ACH). Under your current profile ({round(profile.room_area_sqft)} sq ft), "
        f"running filtration with closed windows cuts indoor PM2.5 by {m_filt.reduction_pct}% (from {m_filt.baseline_value} to {m_filt.post_action_value} µg/m³). "
        f"On a low budget (<₹2,400), a DIY box-fan + MERV-13/HEPA shroud delivers ~220 m³/h CADR. Remember: indoor plants do NOT filter PM2.5."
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
            if snapshot.aqi >= AQI_MODERATE_OUTDOOR_THRESHOLD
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
        return _format_english_filtration_answer(q_low, profile, impact)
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
