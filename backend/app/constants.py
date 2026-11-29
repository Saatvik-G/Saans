"""Versioned scientific, filtration, and emission-factor constants for the Impact Engine.

Every constant includes its physical unit and literature / institutional citation.
"""

from __future__ import annotations

from typing import Final

CONSTANTS_VERSION: Final[str] = "2026.1.0"

# ---------------------------------------------------------------------------
# 1. N95 / FFP2 Respirator Filtration Efficiency (Real-World Fit Adjusted)
# Source: NIOSH 42 CFR Part 84; CDC/NIOSH workplace protection factor studies;
# Cherrie et al. (2018), Occup. Environ. Med. 75(6):446-452 (consumer fit-loss).
# Nominal filter media efficiency is >=95%, but real-world consumer facial seal
# leakage reduces effective PM2.5 reduction to 65%-85% (midpoint 75%).
# ---------------------------------------------------------------------------
N95_REDUCTION_MIN_PCT: Final[float] = 65.0
N95_REDUCTION_MID_PCT: Final[float] = 75.0
N95_REDUCTION_MAX_PCT: Final[float] = 85.0
CLOTH_SURGICAL_REDUCTION_PCT: Final[float] = 25.0

# ---------------------------------------------------------------------------
# 2. Indoor Infiltration & Window Closure Factors (I/O PM2.5 Ratio)
# Source: Chen & Zhao (2011), Atmospheric Environment 45(2):275-288;
# CPCB / IIT Delhi Urban Residential Indoor Air Quality Studies.
# F_inf is the dimensionless fraction of ambient PM2.5 penetrating indoors.
# ---------------------------------------------------------------------------
INFILTRATION_WINDOWS_OPEN: Final[float] = 0.78
INFILTRATION_WINDOWS_CLOSED: Final[float] = 0.42
INFILTRATION_SEALED_GAPS_WET_MOP: Final[float] = 0.34

# Natural air exchange rate (lambda_inf, h^-1) and PM2.5 indoor deposition rate (k_dep, h^-1)
# Source: Nazaroff (2004), Indoor Air 14(s7):175-183.
ACH_NATURAL_INFILTRATION_CLOSED: Final[float] = 0.55  # 1/hour
PM25_NATURAL_DEPOSITION_RATE: Final[float] = 0.35  # 1/hour

# Default residential room ceiling height in meters (approx 9.5 ft)
DEFAULT_ROOM_HEIGHT_M: Final[float] = 2.9
SQFT_TO_SQM: Final[float] = 0.092903

# Typical CADR (Clean Air Delivery Rate in m^3/h)
# Commercial compact HEPA purifier vs DIY Corsi-Rosenthal MERV-13 box fan filter
# Source: Dal Porto et al. (2022), Aerosol Science and Technology 56(6):564-572.
DEFAULT_HEPA_PURIFIER_CADR_M3H: Final[float] = 300.0
DIY_BOX_FAN_FILTER_CADR_M3H: Final[float] = 220.0

# ---------------------------------------------------------------------------
# 3. Cooking Fuel Indoor PM2.5 Contribution (ug/m^3 added during cooking hours)
# Source: WHO Guidelines for Indoor Air Quality: Household Fuel Combustion (2014);
# CEEW India Residential Cooking Emissions Assessment.
# ---------------------------------------------------------------------------
COOKING_PM25_ADDITION_UGM3: Final[dict[str, float]] = {
    "induction": 0.0,
    "lpg": 14.0,
    "biomass": 135.0,
}

# ---------------------------------------------------------------------------
# 4. Passenger Transport Emission Factors (India Urban Context)
# Units: CO2 in grams per passenger-km (g/pkm); PM2.5 (exhaust + non-exhaust) in mg/pkm
# Sources:
# - India GHG Program / WRI India Transport Emission Factors (2015/2023 update)
# - ARAI (Automotive Research Association of India) Emission Factor Project
# - CEEW / TERI Delhi Urban Commute Lifecycle Assessment
# ---------------------------------------------------------------------------
TRANSPORT_CO2_G_PER_PKM: Final[dict[str, float]] = {
    "walk": 0.0,
    "metro": 28.0,
    "bus": 52.0,
    "two_wheeler": 74.0,
    "car": 168.0,
}

TRANSPORT_PM25_MG_PER_PKM: Final[dict[str, float]] = {
    "walk": 0.0,
    "metro": 1.2,
    "bus": 14.5,
    "two_wheeler": 28.0,
    "car": 36.0,
}

# Microenvironment exposure multipliers during transit (ratio to ambient background PM2.5)
# Source: Goel et al. (2015), Atmospheric Environment 105:78-90 (Delhi on-road exposure).
TRANSIT_EXPOSURE_MULTIPLIER: Final[dict[str, float]] = {
    "walk": 1.15,
    "two_wheeler": 1.45,
    "bus": 1.20,
    "car": 0.85,
    "metro": 0.45,
}

# Default daily round-trip commute distance (km) and commuting days per week
DEFAULT_DAILY_COMMUTE_KM: Final[float] = 16.0
COMMUTE_DAYS_PER_WEEK: Final[int] = 5

# ---------------------------------------------------------------------------
# 5. Communication Heuristic: Berkeley Earth Cigarette Equivalence
# Source: Muller & Muller (2015), Berkeley Earth "Air Pollution and Cigarette Equivalence".
# 22 ug/m^3 of 24-hour average PM2.5 exposure ~= 1 cigarette per day in mortality risk.
# WARNING: This is a rough, contested communication heuristic, NEVER medical fact.
# ---------------------------------------------------------------------------
BERKELEY_EARTH_PM25_PER_CIGARETTE_UGM3: Final[float] = 22.0

# ---------------------------------------------------------------------------
# 6. India National Air Quality Index (NAQI) Categories & Thresholds
# Source: Central Pollution Control Board (CPCB), Ministry of Environment, Forest & CC.
# ---------------------------------------------------------------------------
NAQI_BANDS: Final[list[tuple[int, int, str, str]]] = [
    (0, 50, "Good", "Minimal impact"),
    (51, 100, "Satisfactory", "Minor breathing discomfort to sensitive people"),
    (101, 200, "Moderate", "Breathing discomfort to people with lung, asthma and heart conditions"),
    (201, 300, "Poor", "Breathing discomfort to most people on prolonged exposure"),
    (301, 400, "Very Poor", "Respiratory illness on prolonged exposure"),
    (
        401,
        1000,
        "Severe",
        "Affects healthy people and seriously impacts those with existing conditions",
    ),
]
