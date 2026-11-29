"""Localized Hindi action item builders and text templates for deterministic daily plans."""

from __future__ import annotations

from backend.app.models.domain import (
    ActionCategory,
    AirQualitySnapshot,
    EffortLevel,
    HouseholdProfile,
    ImpactSummary,
    PlanActionItem,
    TimeOfDaySlot,
)

HINDI_PLANT_MYTH_NOTE = (
    "महत्वपूर्ण तथ्य: इनडोर पौधे (Indoor Plants) घर के PM2.5 स्मॉग को साफ करने का समाधान नहीं हैं। "
    "NASA/EPA अध्ययनों के अनुसार एक कमरे में HEPA प्यूरीफायर (CADR ~300 m³/h) के बराबर हवा साफ करने के लिए "
    "680 से अधिक पौधों की आवश्यकता होगी। इसके बजाय खिड़की सीलिंग या HEPA/DIY फ़िल्टर का उपयोग करें।"
)

HINDI_SAFETY_DISCLAIMER = (
    "अस्वीकरण: यह सामान्य पर्यावरण और जीवनशैली मार्गदर्शन है, चिकित्सा सलाह या निदान नहीं। "
    "किसी भी स्वास्थ्य समस्या या दवा के लिए हमेशा योग्य डॉक्टर से परामर्श लें।"
)


def build_hindi_headline(
    snapshot: AirQualitySnapshot,
    impact: ImpactSummary,
    best_window: str,
    worst_window: str,
) -> str:
    """Format the 3-second Hindi headline verdict."""
    return (
        f"{snapshot.location.city} में आज AQI {snapshot.aqi} ({snapshot.category.value}) है। "
        f"सुबह {worst_window} के स्मॉग पीक में बाहर जाने से बचें; दोपहर {best_window} सबसे सुरक्षित समय है। "
        f"इस योजना से आपका 24-घंटे का PM2.5 एक्सपोज़र {impact.baseline_pm25_exposure_ugm3} से घटकर "
        f"{impact.post_plan_pm25_exposure_ugm3} µg/m³ ({impact.total_exposure_reduction_pct}% कमी) हो सकता है।"
    )


def _hindi_morning_and_commute(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
) -> list[PlanActionItem]:
    """Build Morning and Commute PlanActionItems in Hindi."""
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


def _hindi_daytime_actions(
    snapshot: AirQualitySnapshot,
    impact: ImpactSummary,
) -> list[PlanActionItem]:
    """Build Daytime outdoor shift and N95 respirator actions in Hindi."""
    m_shift = impact.action_impacts["shift_outdoor_window"]
    m_mask = impact.action_impacts["wear_n95_respirator"]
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
    ]


def _hindi_evening_and_night(
    profile: HouseholdProfile,
    impact: ImpactSummary,
    cost_band_filter: str,
) -> list[PlanActionItem]:
    """Build Evening clean cooking and Night room filtration actions in Hindi."""
    m_cook = impact.action_impacts["clean_cooking_and_no_incense"]
    m_filt = impact.action_impacts["indoor_air_filtration"]
    return [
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


def build_hindi_plan_actions(
    snapshot: AirQualitySnapshot,
    profile: HouseholdProfile,
    impact: ImpactSummary,
    cost_band_filter: str,
) -> list[PlanActionItem]:
    """Assemble all 6 chronological Hindi daily plan actions."""
    return [
        *_hindi_morning_and_commute(snapshot, profile, impact),
        *_hindi_daytime_actions(snapshot, impact),
        *_hindi_evening_and_night(profile, impact, cost_band_filter),
    ]
