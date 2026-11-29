"""Neighborhood Action Brief builder for Resident Welfare Associations (RWAs) and schools."""

from __future__ import annotations

from backend.app.models.api import (
    CommunityBriefRequest,
    CommunityBriefResponse,
    CommunityCollectiveAction,
)
from backend.app.models.domain import (
    AirQualitySnapshot,
    CommuteMode,
    ConfidenceLevel,
    SupportedLanguage,
    TransportEmissionImpact,
)
from backend.app.services.impact_engine import compute_transport_emission_impact

_OPEN_BURNING_PM25_G_PER_HOUSEHOLD_WEEK = 4.2


def _build_hindi_collective_actions(
    snapshot: AirQualitySnapshot,
    n_households: int,
    transport: TransportEmissionImpact,
) -> list[CommunityCollectiveAction]:
    """Construct the 5 localized Hindi RWA and school collective actions."""
    return [
        CommunityCollectiveAction(
            order=1,
            title="शून्य कचरा व पत्ती जलाना शपथ (No-Burning Pledge)",
            target_group="RWA, सुरक्षा गार्ड और सफाई कर्मचारी",
            description="सोसाइटी में सूखी पत्तियां या कचरा जलाने पर पूर्ण प्रतिबंध; गार्डों को रात में इलेक्ट्रिक हीटर व गर्म कंबल दें।",
            verification_tip="रात्रि गश्त लॉग और कम्पोस्ट पिट का उपयोग।",
        ),
        CommunityCollectiveAction(
            order=2,
            title="धूल नियंत्रण और गीली सफाई प्रोटोकॉल",
            target_group="RWA रखरखाव और निर्माण स्थल",
            description="सुबह सूखी झाड़ू के बजाय पानी का छिड़काव और गीली सफाई; निर्माण सामग्री को तिरपाल से ढकें।",
            verification_tip="सुबह 07:00 बजे गेट और सड़कों पर पानी का छिड़काव।",
        ),
        CommunityCollectiveAction(
            order=3,
            title="सोसाइटी कारपूल और मेट्रो शटल बोर्ड",
            target_group="दैनिक ऑफिस यात्री",
            description=f"{n_households} परिवारों द्वारा कार से मेट्रो/कारपूल में शिफ्ट करने पर प्रति सप्ताह {transport.co2_avoided_kg_per_week} kg CO2 बचता है।",
            verification_tip="व्हाट्सएप/नोटिस बोर्ड पर सेक्टर-वार कारपूल मिलान।",
        ),
        CommunityCollectiveAction(
            order=4,
            title="स्कूल और पार्क बाहरी गतिविधि समय-सारणी",
            target_group="स्थानीय स्कूल और माता-पिता",
            description=f"सुबह {snapshot.worst_window.start_hour}–{snapshot.worst_window.end_hour} के स्मॉग पीक में आउटडोर स्पोर्ट्स बंद रखें; दोपहर {snapshot.best_window.start_hour}–{snapshot.best_window.end_hour} का उपयोग करें।",
            verification_tip="स्कूल नोटिस बोर्ड पर दैनिक AQI फ्लैग।",
        ),
        CommunityCollectiveAction(
            order=5,
            title="नो-आइडलिंग (No-Idling) गेट ज़ोन",
            target_group="स्कूल बसें, डिलीवरी वैन और निवासी",
            description="स्कूल गेट और सोसाइटी ड्रॉप-ऑफ पर 20 सेकंड से अधिक रुकने पर इंजन तुरंत बंद करें।",
            verification_tip="गेट पर 'इंजन बंद करें' साइनेज।",
        ),
    ]


def _build_english_collective_actions(
    req: CommunityBriefRequest,
    snapshot: AirQualitySnapshot,
    n_households: int,
    transport: TransportEmissionImpact,
) -> list[CommunityCollectiveAction]:
    """Construct the 5 English RWA and school collective actions."""
    return [
        CommunityCollectiveAction(
            order=1,
            title="Zero Biomass & Leaf-Burning Pledge + Electric Guard Heaters",
            target_group="RWA Management & Night Security Staff",
            description="Equip security booths with electric quartz heaters and warm blankets so guards never burn wood, coal, or dry leaves during winter nights.",
            verification_tip="Inspect guard posts at 21:00 and compost all garden leaf litter.",
        ),
        CommunityCollectiveAction(
            order=2,
            title="Wet-Sweeping & Anti-Dust Sprinkling Protocol",
            target_group="Sanitation Crew & Local Construction Sites",
            description="Ban dry broom sweeping of internal roads during 06:00–10:00 inversion hours; sprinkle recycled STP water before sweeping and cover construction debris.",
            verification_tip="Daily 07:00 damp-road check at society gates.",
        ),
        CommunityCollectiveAction(
            order=3,
            title="RWA Carpool & Metro Feeder Board",
            target_group=f"{n_households} Commuting Households",
            description=f"Shifting {req.avg_commute_Shift_km_per_day} km/day from solo cars to metro/carpool saves {transport.co2_avoided_kg_per_week} kg CO2 and {transport.pm25_avoided_g_per_week} g road PM2.5 every week.",
            verification_tip="Pin shared departure slots on the RWA community notice board.",
        ),
        CommunityCollectiveAction(
            order=4,
            title="School & Park Diurnal Activity Schedule",
            target_group="Schools, Crèches & Parents",
            description=f"Shift morning assemblies and outdoor recess away from the {snapshot.worst_window.start_hour}–{snapshot.worst_window.end_hour} smog trap into the {snapshot.best_window.start_hour}–{snapshot.best_window.end_hour} solar mixing window.",
            verification_tip="Display color + icon + text AQI flag at school entrance by 07:30.",
        ),
        CommunityCollectiveAction(
            order=5,
            title="Zero-Idling Drop-Off & Delivery Zones",
            target_group="School Buses, Cabs & Delivery Riders",
            description="Enforce a strict 20-second engine-off rule at school gates and RWA entry barriers to cut localized tailpipe PM2.5 plumes at child breathing height.",
            verification_tip="Gate marshals prompt idling vehicles during 07:30–09:00 rush.",
        ),
    ]


def _build_school_advisory(snapshot: AirQualitySnapshot, language: SupportedLanguage) -> str:
    """Build localized school outdoor physical education advisory string."""
    best = f"{snapshot.best_window.start_hour}–{snapshot.best_window.end_hour}"
    worst = f"{snapshot.worst_window.start_hour}–{snapshot.worst_window.end_hour}"
    if language == SupportedLanguage.HI:
        if snapshot.aqi >= 201:
            return f"स्कूल सलाह (AQI {snapshot.aqi} - {snapshot.category.value}): सुबह की बाहरी प्रार्थना और खेल स्थगित करें; केवल दोपहर {best} के बीच हल्की गतिविधि रखें।"
        return f"स्कूल सलाह: बाहरी खेल दोपहर {best} में सुरक्षित हैं।"

    if snapshot.aqi >= 201:
        return f"School Outdoor Advisory (AQI {snapshot.aqi} — {snapshot.category.value}): Suspend early-morning outdoor assemblies and vigorous sports during {worst}; move activities indoors or to {best}."
    return f"School Outdoor Advisory: Outdoor physical education is safest between {snapshot.best_window.start_hour} and {snapshot.best_window.end_hour}."


def _build_shareable_text(
    snapshot: AirQualitySnapshot,
    advisory: str,
    n_households: int,
    co2_kg: float,
    total_pm25_g: float,
    language: SupportedLanguage,
) -> str:
    """Format one-page plain-text dispatch for WhatsApp / RWA notice boards."""
    best = f"{snapshot.best_window.start_hour}–{snapshot.best_window.end_hour}"
    worst = f"{snapshot.worst_window.start_hour}–{snapshot.worst_window.end_hour}"
    if language == SupportedLanguage.HI:
        return (
            f"【सांस (Saans) पड़ोस कार्य पत्रक — {snapshot.location.city}】\n"
            f"आज का AQI: {snapshot.aqi} ({snapshot.category.value}) | PM2.5: {snapshot.pm25_ugm3} µg/m³\n"
            f"सबसे सुरक्षित बाहरी समय: {best} | पीक स्मॉग: {worst}\n"
            f"{advisory}\n"
            f"सामूहिक प्रभाव ({n_households} परिवार): प्रति सप्ताह {co2_kg} kg CO2 और {total_pm25_g} g PM2.5 उत्सर्जन में कमी।"
        )
    return (
        f"[Saans Neighborhood Action Brief — {snapshot.location.city}]\n"
        f"Today's AQI: {snapshot.aqi} ({snapshot.category.value}) | PM2.5: {snapshot.pm25_ugm3} µg/m³\n"
        f"Safest Outdoor Window: {best} | Peak Smog Trap: {worst}\n"
        f"{advisory}\n"
        f"5 Collective Actions: 1) Electric heaters for guards (no leaf/wood burning), 2) Wet-sweeping roads, "
        f"3) Metro/carpool shift, 4) Afternoon school sports shift, 5) Zero-idling gates.\n"
        f"Collective Weekly Impact ({n_households} households): {co2_kg} kg CO2 avoided + {total_pm25_g} g PM2.5 avoided."
    )


def build_community_action_brief(
    req: CommunityBriefRequest,
    snapshot: AirQualitySnapshot,
) -> CommunityBriefResponse:
    """Build deterministic Neighborhood Action Brief for RWAs and schools with collective impact."""
    n_households = req.participating_households
    transport = compute_transport_emission_impact(
        from_mode=CommuteMode.CAR,
        daily_commute_km=req.avg_commute_Shift_km_per_day,
        can_work_from_home=False,
        households_count=n_households,
    )
    waste_pm25_g = round(n_households * _OPEN_BURNING_PM25_G_PER_HOUSEHOLD_WEEK, 1)
    advisory = _build_school_advisory(snapshot, req.language)
    actions = (
        _build_hindi_collective_actions(snapshot, n_households, transport)
        if req.language == SupportedLanguage.HI
        else _build_english_collective_actions(req, snapshot, n_households, transport)
    )
    total_pm25_g = round(transport.pm25_avoided_g_per_week + waste_pm25_g, 1)
    share_text = _build_shareable_text(
        snapshot,
        advisory,
        n_households,
        transport.co2_avoided_kg_per_week,
        total_pm25_g,
        req.language,
    )
    return CommunityBriefResponse(
        location=snapshot.location,
        aqi=snapshot.aqi,
        category=snapshot.category.value,
        dominant_pollutant=snapshot.dominant_pollutant,
        pm25_ugm3=snapshot.pm25_ugm3,
        participating_households=n_households,
        school_outdoor_advisory=advisory,
        collective_actions=actions,
        weekly_co2_avoided_kg=transport.co2_avoided_kg_per_week,
        weekly_pm25_avoided_g=transport.pm25_avoided_g_per_week,
        waste_burning_pm25_avoided_g=waste_pm25_g,
        formula=(
            f"CO2_kg = N ({n_households}) * {req.avg_commute_Shift_km_per_day} km/day * 5 days * (168 - 28) g/km / 1000; "
            f"PM2.5_g = Transit_PM2.5 ({transport.pm25_avoided_g_per_week} g) + No_Burn_PM2.5 ({n_households} * 4.2 g)"
        ),
        assumptions=[
            *transport.assumptions,
            "Preventing open garden/waste burning avoids ~4.2 g direct PM2.5 per participating household per week (CPCB/IIT Kanpur inventory).",
        ],
        confidence=ConfidenceLevel.MEDIUM,
        shareable_text=share_text,
        demo_mode=snapshot.demo_mode,
    )
