"""Localized deterministic daily plan and emergency guidance builders for English and Hindi."""

from __future__ import annotations

from backend.app.models.api import EmergencyGuidanceCard, PersonalizedPlanResponse
from backend.app.models.domain import (
    ActionCategory,
    AirQualitySnapshot,
    AQICategory,
    BudgetBand,
    EffortLevel,
    HouseholdProfile,
    ImpactSummary,
    PlanActionItem,
    SupportedLanguage,
    TimeOfDaySlot,
)


def build_emergency_guidance_card(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    language: SupportedLanguage,
) -> EmergencyGuidanceCard:
    """Build non-diagnostic emergency warning card for Severe/Very Poor days or sensitive groups."""
    is_visible = (
        snapshot.aqi >= 301
        or snapshot.category in (AQICategory.VERY_POOR, AQICategory.SEVERE)
        or (profile.has_sensitive_member and snapshot.aqi >= 201)
        or (profile.has_children_under_5 and snapshot.aqi >= 250)
    )
    if language == SupportedLanguage.HI:
        return EmergencyGuidanceCard(
            visible=is_visible,
            headline="डॉक्टर से कब संपर्क करें (आपातकालीन लक्षण चेतावनी)",
            when_to_seek_help=[
                "आराम करते समय भी सांस फूलना, सीने में जकड़न या तेज़ घरघराहट होना।",
                "बच्चों या बुजुर्गों में लगातार खांसी, होंठ/नाखून नीले पड़ना या असामान्य सुस्ती।",
                "चक्कर आना, दिल की धड़कन तेज़ होना या पहले से निर्धारित इनहेलर से राहत न मिलना।",
            ],
            helpline_note="आपातकाल में तुरंत अपने चिकित्सक से मिलें या राष्ट्रीय आपातकालीन नंबर 112 / एम्बुलेंस 108 पर कॉल करें।",
            medical_disclaimer="सांस (Saans) केवल सामान्य स्वास्थ्य और पर्यावरण मार्गदर्शन देता है—यह चिकित्सा निदान या दवा की सलाह नहीं है।",
        )
    return EmergencyGuidanceCard(
        visible=is_visible,
        headline="When to Contact a Doctor (Emergency Red-Flag Symptoms)",
        when_to_seek_help=[
            "Shortness of breath at rest, persistent chest tightness, or audible wheezing.",
            "In children under 5 or elderly: rapid shallow breathing, nostrils flaring, or unusual lethargy.",
            "Dizziness, irregular heartbeat, or symptoms that do not improve after using a doctor-prescribed rescue plan.",
        ],
        helpline_note="Seek immediate clinical care or call national emergency helpline 112 / ambulance 108 if red-flag symptoms appear.",
        medical_disclaimer="Saans provides general environmental wellness guidance only—never medical diagnosis, prescriptions, or medication dosages.",
    )


def _select_filter_cost_band(profile: HouseholdProfile) -> str:
    """Return cost band string for the bedroom filtration action."""
    if profile.has_purifier:
        return "₹0 (Use existing purifier)"
    if profile.budget_band != BudgetBand.MODERATE:
        return "₹1,500–₹2,400 (Low: DIY Box-Fan + MERV13/HEPA)"
    return "₹8,500–₹14,000 (Moderate: HEPA Purifier)"


def _build_hindi_morning_and_commute(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> list[PlanActionItem]:
    """Build Morning and Commute actions in Hindi."""
    m_win = impact.action_impacts["window_sealing_and_wet_mop"]
    m_com = impact.action_impacts["low_emission_commute_shift"]
    worst = f"{snapshot.worst_window.start_hour}–{snapshot.worst_window.end_hour}"
    return [
        PlanActionItem(
            action_id="morning-window-seal",
            title="सुबह स्मॉग पीक में खिड़कियां बंद रखें और गीला पोछा लगाएं (₹0 हैक)",
            why=f"सुबह {worst} के बीच बाहरी PM2.5 {snapshot.worst_window.average_pm25_ugm3} µg/m³ तक पहुंच जाता है। खिड़कियां बंद रखने और गीले पोछे से इनडोर घुसपैठ में {m_win.reduction_pct}% की कमी आती है।",
            steps=[
                f"सुबह {snapshot.worst_window.start_hour} से {snapshot.worst_window.end_hour} तक सभी बाहरी खिड़कियां और दरवाजों की दरारें कपड़े/टेप से बंद रखें।",
                "सूखी झाड़ू न लगाएं (यह धूल उड़ाती है); फर्श पर केवल गीला पोछा (Wet-mopping) लगाएं।",
                "अगरबत्ती, धूप, मच्छर कॉइल या रूम स्प्रे न जलाएं।",
            ],
            effort=EffortLevel.LOW,
            cost_inr_band="₹0 (शून्य बजट)",
            time_of_day=TimeOfDaySlot.MORNING,
            action_category=ActionCategory.INDOOR_AIR_HACK,
            evidence_note="बंद खिड़कियां + गीला पोछा इनडोर घुसपैठ गुणांक (F_inf) को 0.78 से घटाकर 0.34 करता है।",
            impact=m_win,
        ),
        PlanActionItem(
            action_id="commute-low-emission",
            title=f"कम-उत्सर्जन यात्रा ({profile.commute_mode.value} → {impact.transport_impact.to_mode.value}) और फिटेड N95 मास्क",
            why=f"यात्रा मोड बदलने से प्रति सप्ताह {impact.transport_impact.co2_avoided_kg_per_week} kg CO2 और {impact.transport_impact.pm25_avoided_g_per_week} g PM2.5 उत्सर्जन बचता है, और आपका यात्रा एक्सपोज़र {m_com.reduction_pct}% कम होता है।",
            steps=[
                "संभव हो तो मेट्रो/सार्वजनिक परिवहन या कारपूल चुनें और ट्रैफिक सिग्नल पर इंजन बंद रखें।",
                "दोपहिया या सड़क पर चलते समय सिर के दोनों स्ट्रैप वाला N95/FFP2 मास्क पहनें (नाक की क्लिप दबाएं)।",
                "कपड़े या सर्जिकल मास्क PM2.5 से पर्याप्त सुरक्षा नहीं देते।",
            ],
            effort=EffortLevel.MED,
            cost_inr_band="₹40–₹150 (N95 मास्क / मेट्रो किराया)",
            time_of_day=TimeOfDaySlot.COMMUTE,
            action_category=ActionCategory.LOW_EMISSION_ROUTINE,
            evidence_note="ARAI/WRI उत्सर्जन कारक और NIOSH N95 फिट-लॉस अध्ययन (65%–85% वास्तविक सुरक्षा)।",
            impact=m_com,
        ),
    ]


def _build_hindi_daytime_to_night(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
    cost_band_filter: str,
) -> list[PlanActionItem]:
    """Build Daytime, Evening, and Night actions in Hindi."""
    m_shift = impact.action_impacts["shift_outdoor_window"]
    m_mask = impact.action_impacts["wear_n95_respirator"]
    m_cook = impact.action_impacts["clean_cooking_and_no_incense"]
    m_filt = impact.action_impacts["indoor_air_filtration"]
    best = f"{snapshot.best_window.start_hour}–{snapshot.best_window.end_hour}"
    return [
        PlanActionItem(
            action_id="daytime-outdoor-shift",
            title=f"बाहरी काम और वेंटिलेशन दोपहर {best} के बीच करें",
            why=f"दोपहर की धूप से प्रदूषक ऊपर उठते हैं, जिससे PM2.5 घटकर {snapshot.best_window.average_pm25_ugm3} µg/m³ रह जाता है ({m_shift.reduction_pct}% कम एक्सपोज़र)।",
            steps=[
                f"बच्चों का खेलना, बुजुर्गों की सैर या बाजार के काम {snapshot.best_window.start_hour} से {snapshot.best_window.end_hour} के बीच ही रखें।",
                "घर में ताजी हवा (Cross-ventilation) के लिए केवल इसी दोपहर की खिड़की में 20-30 मिनट खिड़कियां खोलें।",
            ],
            effort=EffortLevel.LOW,
            cost_inr_band="₹0 (शून्य बजट)",
            time_of_day=TimeOfDaySlot.DAYTIME,
            action_category=ActionCategory.LOW_EMISSION_ROUTINE,
            evidence_note="दोपहर में बाउंड्री-लेयर की ऊंचाई बढ़ने से सतह पर PM2.5 घनत्व सबसे कम होता है।",
            impact=m_shift,
        ),
        PlanActionItem(
            action_id="daytime-n95-protection",
            title="बाहर निकलते समय सही फिटिंग वाला N95 / FFP2 मास्क पहनें",
            why=f"एक अच्छी तरह फिट N95 मास्क वास्तविक परिस्थितियों में साँस में जाने वाले PM2.5 को {m_mask.reduction_pct}% (रेंज {m_mask.range_low_pct}%–{m_mask.range_high_pct}%) तक घटाता है।",
            steps=[
                "मास्क को नाक के पुल पर दोनों उंगलियों से दबाकर सील करें ताकि हवा किनारों से लीक न हो।",
                "कान के लूप की तुलना में सिर के पीछे जाने वाले दो स्ट्रैप (Headband) बेहतर सील देते हैं।",
            ],
            effort=EffortLevel.LOW,
            cost_inr_band="₹50–₹180 (कम बजट)",
            time_of_day=TimeOfDaySlot.DAYTIME,
            action_category=ActionCategory.INDOOR_AIR_HACK,
            evidence_note="Cherrie et al. (2018) के अनुसार चेहरे की सील के साथ N95 65%–85% PM2.5 रोकता है।",
            impact=m_mask,
        ),
        PlanActionItem(
            action_id="evening-clean-cooking",
            title="शाम की रसोई में इंडक्शन/एग्जॉस्ट फैन का उपयोग और बायोमास/धूप से बचाव",
            why=f"रसोई के धुएं और अगरबत्ती को रोकने से शाम के इनडोर PM2.5 पीक में {m_cook.reduction_pct}% की कमी आती है ({m_cook.baseline_value} से {m_cook.post_action_value} µg/m³)।",
            steps=[
                "पानी उबालने या चाय/सूप के लिए इंडक्शन या इलेक्ट्रिक केतली का उपयोग करें।",
                "LPG पर खाना बनाते समय किचन एग्जॉस्ट फैन या चिमनी अवश्य चलाएं और बेडरूम का दरवाजा बंद रखें।",
                "सर्दियों में कचरा, पत्तियां या कोयला/लकड़ी कभी न जलाएं।",
            ],
            effort=EffortLevel.LOW,
            cost_inr_band="₹0–₹1,800 (स्वच्छ ईंधन विकल्प)",
            time_of_day=TimeOfDaySlot.EVENING,
            action_category=ActionCategory.SUSTAINABLE_ALTERNATIVE,
            evidence_note="WHO घरेलू ईंधन दिशानिर्देश: इंडक्शन और वेंटिलेशन इनडोर दहन कणों को समाप्त करते हैं।",
            impact=m_cook,
        ),
        PlanActionItem(
            action_id="night-room-filtration",
            title=f"रात को सोने के कमरे ({round(profile.room_area_sqft)} sq ft) में HEPA या DIY बॉक्स-फैन फ़िल्टर चलाएं",
            why=f"यह कमरे में {impact.room_ach_with_filtration} ACH (Air Changes/Hour) प्रदान करता है और रात के PM2.5 को {m_filt.reduction_pct}% घटाकर {m_filt.post_action_value} µg/m³ पर लाता है। पौधे यह काम नहीं कर सकते।",
            steps=[
                f"आपके {round(profile.room_area_sqft)} sq ft कमरे में 4.8 ACH के लिए न्यूनतम {impact.recommended_cadr_m3h} m³/h CADR की आवश्यकता है।",
                "कम बजट में: एक 20-इंच टेबल/बॉक्स फैन के आगे MERV-13 या HEPA फ़िल्टर टेप से जोड़ें (DIY Corsi-Rosenthal बॉक्स)।",
                "सोने से 30 मिनट पहले दरवाजा और खिड़की बंद करके फ़िल्टर चलाएं।",
            ],
            effort=EffortLevel.MED,
            cost_inr_band=cost_band_filter,
            time_of_day=TimeOfDaySlot.NIGHT,
            action_category=ActionCategory.INDOOR_AIR_HACK,
            evidence_note="Dal Porto et al. (2022): DIY पंखा-फ़िल्टर कम लागत में उच्च CADR प्रदान करता है।",
            impact=m_filt,
        ),
    ]


def _build_english_morning_and_commute(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> list[PlanActionItem]:
    """Build Morning and Commute actions in English."""
    m_win = impact.action_impacts["window_sealing_and_wet_mop"]
    m_com = impact.action_impacts["low_emission_commute_shift"]
    return [
        PlanActionItem(
            action_id="morning-window-seal",
            title="Seal windows during morning inversion & wet-mop floors (₹0 Hack)",
            why=f"Outdoor PM2.5 spikes to {snapshot.worst_window.average_pm25_ugm3} µg/m³ between {snapshot.worst_window.start_hour} and {snapshot.worst_window.end_hour}. Sealing window gaps and wet-mopping cuts indoor particle infiltration by {m_win.reduction_pct}%.",
            steps=[
                f"Keep exterior windows latched shut from {snapshot.worst_window.start_hour} to {snapshot.worst_window.end_hour} and block door-bottom drafts with a rolled towel.",
                "Replace dry broom sweeping with damp mopping so settled PM2.5 and dust are not resuspended.",
                "Avoid burning incense (agarbatti), dhoop, mosquito coils, or aerosol sprays indoors.",
            ],
            effort=EffortLevel.LOW,
            cost_inr_band="₹0 (Zero budget)",
            time_of_day=TimeOfDaySlot.MORNING,
            action_category=ActionCategory.INDOOR_AIR_HACK,
            evidence_note="Lowers residential infiltration factor (F_inf) from 0.78 (unsealed) to 0.34 (sealed + wet-mopped).",
            impact=m_win,
        ),
        PlanActionItem(
            action_id="commute-low-emission",
            title=f"Low-emission commute shift ({profile.commute_mode.value} → {impact.transport_impact.to_mode.value}) + fitted N95",
            why=f"Shifting commute mode avoids {impact.transport_impact.co2_avoided_kg_per_week} kg CO2/week and {impact.transport_impact.pm25_avoided_g_per_week} g PM2.5/week while cutting your personal transit exposure by {m_com.reduction_pct}%.",
            steps=[
                "Take the metro, shared public transit, or carpool instead of solo vehicle trips; switch off engines at red lights over 20 seconds.",
                "Wear a head-strapped N95/FFP2 respirator during road transit and mold the metal nose clip firmly.",
                "If remote work is available on Severe AQI days, work from home to eliminate peak road tailpipe exposure.",
            ],
            effort=EffortLevel.MED,
            cost_inr_band="₹40–₹150 (Low: N95 + metro fare)",
            time_of_day=TimeOfDaySlot.COMMUTE,
            action_category=ActionCategory.LOW_EMISSION_ROUTINE,
            evidence_note="Based on WRI India / ARAI passenger-km emission factors and on-road microenvironment studies.",
            impact=m_com,
        ),
    ]


def _build_english_daytime_to_night(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
    cost_band_filter: str,
) -> list[PlanActionItem]:
    """Build Daytime, Evening, and Night actions in English."""
    m_shift = impact.action_impacts["shift_outdoor_window"]
    m_mask = impact.action_impacts["wear_n95_respirator"]
    m_cook = impact.action_impacts["clean_cooking_and_no_incense"]
    m_filt = impact.action_impacts["indoor_air_filtration"]
    best = f"{snapshot.best_window.start_hour}–{snapshot.best_window.end_hour}"
    return [
        PlanActionItem(
            action_id="daytime-outdoor-shift",
            title=f"Time outdoor errands & brief ventilation to {best}",
            why=f"Afternoon solar heating lifts the atmospheric boundary layer, dropping PM2.5 to {snapshot.best_window.average_pm25_ugm3} µg/m³ ({m_shift.reduction_pct}% lower than peak hours).",
            steps=[
                f"Schedule walks, school pickups, or market errands strictly inside the {best} window.",
                "Crack windows open for 20 minutes only during this afternoon dip to flush indoor CO2, then re-seal before 16:30.",
            ],
            effort=EffortLevel.LOW,
            cost_inr_band="₹0 (Zero budget)",
            time_of_day=TimeOfDaySlot.DAYTIME,
            action_category=ActionCategory.LOW_EMISSION_ROUTINE,
            evidence_note="Diurnal dispersion cycle reduces ground-level particulate concentration by 35%–55% mid-afternoon.",
            impact=m_shift,
        ),
        PlanActionItem(
            action_id="daytime-n95-protection",
            title="Wear a well-fitted N95 / FFP2 respirator outdoors (Fit-Check Routine)",
            why=f"A properly sealed N95/FFP2 cuts inhaled PM2.5 by {m_mask.reduction_pct}% (conservative range {m_mask.range_low_pct}%–{m_mask.range_high_pct}% accounting for real-world fit loss).",
            steps=[
                "Press the nose bridge wire with both index fingers and perform a quick exhale check for edge leaks.",
                "Prefer dual head-straps over ear-loops; cloth hankies and surgical masks leak 70%+ of fine PM2.5 aerosols.",
            ],
            effort=EffortLevel.LOW,
            cost_inr_band="₹50–₹180 (Low budget)",
            time_of_day=TimeOfDaySlot.DAYTIME,
            action_category=ActionCategory.INDOOR_AIR_HACK,
            evidence_note="NIOSH / Cherrie et al. (2018) real-world consumer facial-seal protection factor range.",
            impact=m_mask,
        ),
        PlanActionItem(
            action_id="evening-clean-cooking",
            title="Switch evening cooking to induction / exhaust ventilation & zero biomass",
            why=f"Eliminating unvented cooking and incense spikes lowers evening indoor PM2.5 by {m_cook.reduction_pct}% (from {m_cook.baseline_value} to {m_cook.post_action_value} µg/m³).",
            steps=[
                "Use an induction cooktop, electric kettle, or microwave for boiling and reheating to reduce indoor gas combustion.",
                "Run the kitchen exhaust fan during all frying/tadka and close bedroom doors so cooking plumes do not migrate.",
                "Support neighborhood clean-heating alternatives instead of open wood, coal, or leaf fires for warmth.",
            ],
            effort=EffortLevel.LOW,
            cost_inr_band="₹0–₹1,800 (Zero to Low budget)",
            time_of_day=TimeOfDaySlot.EVENING,
            action_category=ActionCategory.SUSTAINABLE_ALTERNATIVE,
            evidence_note="WHO Household Fuel Combustion Guidelines & CEEW India residential indoor source inventory.",
            impact=m_cook,
        ),
        PlanActionItem(
            action_id="night-room-filtration",
            title=f"Create a clean-air sleeping zone ({round(profile.room_area_sqft)} sq ft room, target CADR ≥ {impact.recommended_cadr_m3h} m³/h)",
            why=f"Delivers {impact.room_ach_with_filtration} air changes/hour, cutting bedroom PM2.5 by {m_filt.reduction_pct}% to {m_filt.post_action_value} µg/m³ during 8 hours of sleep. (Note: indoor plants are NOT a solution.)",
            steps=[
                f"For your {round(profile.room_area_sqft)} sq ft bedroom, size your purifier or DIY fan-filter to at least {impact.recommended_cadr_m3h} m³/h CADR (4.8 ACH).",
                "Low-budget DIY hack: Tape a MERV-13 / HEPA filter shroud onto a 20-inch box fan (Corsi-Rosenthal setup) for ~220 m³/h CADR at <₹2,200.",
                "Close bedroom doors 30 minutes before sleep and keep the unit away from curtains or corners.",
            ],
            effort=EffortLevel.MED,
            cost_inr_band=cost_band_filter,
            time_of_day=TimeOfDaySlot.NIGHT,
            action_category=ActionCategory.INDOOR_AIR_HACK,
            evidence_note="Steady-state mass-balance model (Nazaroff 2004) & Dal Porto et al. (2022) DIY filtration tests.",
            impact=m_filt,
        ),
    ]


def build_deterministic_plan(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
    language: SupportedLanguage,
    demo_mode: bool,
) -> PersonalizedPlanResponse:
    """Build a location- and profile-tailored plan using deterministic impact numbers."""
    cost_band_filter = _select_filter_cost_band(profile)
    best = f"{snapshot.best_window.start_hour}–{snapshot.best_window.end_hour}"
    worst = f"{snapshot.worst_window.start_hour}–{snapshot.worst_window.end_hour}"

    if language == SupportedLanguage.HI:
        headline = (
            f"{snapshot.location.city} में आज AQI {snapshot.aqi} ({snapshot.category.value}) है। "
            f"सुबह {worst} के स्मॉग पीक में बाहर जाने से बचें; दोपहर {best} सबसे सुरक्षित समय है। "
            f"इस योजना से आपका 24-घंटे का PM2.5 एक्सपोज़र {impact.baseline_pm25_exposure_ugm3} से घटकर "
            f"{impact.post_plan_pm25_exposure_ugm3} µg/m³ ({impact.total_exposure_reduction_pct}% कमी) हो सकता है।"
        )
        plant_myth = (
            "महत्वपूर्ण तथ्य: इनडोर पौधे (Indoor Plants) घर के PM2.5 स्मॉग को साफ करने का समाधान नहीं हैं। "
            "NASA/EPA अध्ययनों के अनुसार एक कमरे में HEPA प्यूरीफायर (CADR ~300 m³/h) के बराबर हवा साफ करने के लिए "
            "680 से अधिक पौधों की आवश्यकता होगी। इसके बजाय खिड़की सीलिंग या HEPA/DIY फ़िल्टर का उपयोग करें।"
        )
        disclaimer = (
            "अस्वीकरण: यह सामान्य पर्यावरण और जीवनशैली मार्गदर्शन है, चिकित्सा सलाह या निदान नहीं। "
            "किसी भी स्वास्थ्य समस्या या दवा के लिए हमेशा योग्य डॉक्टर से परामर्श लें।"
        )
        actions = [
            *_build_hindi_morning_and_commute(snapshot, profile, impact),
            *_build_hindi_daytime_to_night(snapshot, profile, impact, cost_band_filter),
        ]
    else:
        headline = (
            f"Today's AQI in {snapshot.location.city} is {snapshot.aqi} ({snapshot.category.value}). "
            f"Stay indoors during the {worst} smog peak; shift necessary outdoor time to {best}. "
            f"Following this plan lowers your estimated 24h PM2.5 exposure from {impact.baseline_pm25_exposure_ugm3} "
            f"to {impact.post_plan_pm25_exposure_ugm3} µg/m³ ({impact.total_exposure_reduction_pct}% reduction)."
        )
        plant_myth = (
            "Reality check on indoor plants: Houseplants are NOT a solution for winter smog or PM2.5. "
            "Peer-reviewed chamber studies show their Clean Air Delivery Rate (CADR) is negligible—you would need "
            "680+ potted plants in a single bedroom to match one compact HEPA purifier or DIY box-fan filter."
        )
        disclaimer = (
            "General wellness & environmental guidance only — not medical advice, diagnosis, or treatment. "
            "Always follow your physician's action plan for asthma, respiratory, or cardiovascular conditions."
        )
        actions = [
            *_build_english_morning_and_commute(snapshot, profile, impact),
            *_build_english_daytime_to_night(snapshot, profile, impact, cost_band_filter),
        ]

    return PersonalizedPlanResponse(
        location=snapshot.location,
        snapshot=snapshot,
        profile=profile,
        language=language,
        headline_verdict=headline,
        indoor_plant_myth_note=plant_myth,
        actions=actions,
        severe_day_top_actions=[actions[0], actions[5], actions[3]],
        impact_summary=impact,
        safety_disclaimer=disclaimer,
        emergency_card=build_emergency_guidance_card(snapshot, profile, language),
        demo_mode=demo_mode,
        generation_source="deterministic-fallback",
    )
