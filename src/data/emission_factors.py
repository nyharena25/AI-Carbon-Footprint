"""
International GHG Emission Factors & Benchmarks (2024–2025).

Primary sources:
  - Ember Global Electricity Review 2024/2025 & IEA Emissions Factors 2024
  - UK DESNZ / DEFRA Greenhouse Gas Reporting Conversion Factors 2024
  - ADEME Base Empreinte 2024 (France / EU)
  - IPCC AR6 WG1 GWP100 (2021, current regulatory standard)
  - Global Carbon Project 2024 (per-capita national emissions)
  - Poore & Nemecek / Our World in Data / ADEME 2024 (dietary footprints)
  - US EPA USEEIO v2.0 / Exiobase 3 (Scope 3 spend-based factors)
  - Cloud Carbon Footprint (CCF) 2024 & provider sustainability disclosures
"""

from __future__ import annotations

from enum import Enum


class FuelType(str, Enum):
    PETROL = "petrol"
    DIESEL = "diesel"
    NATURAL_GAS = "natural_gas"
    LPG = "lpg"
    COAL = "coal"
    HEATING_OIL = "heating_oil"
    JET_FUEL = "jet_fuel"
    WOOD_PELLETS = "wood_pellets"


class FlightClass(str, Enum):
    ECONOMY = "economy"
    PREMIUM_ECONOMY = "premium_economy"
    BUSINESS = "business"
    FIRST = "first"


class FlightHaul(str, Enum):
    DOMESTIC = "domestic"  # < 500 km
    SHORT = "short"        # 500 – 1500 km
    MEDIUM = "medium"      # 1500 – 3700 km
    LONG = "long"          # >= 3700 km


class CloudProvider(str, Enum):
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"
    GENERIC = "generic"


# ── Scope 1: Stationary & Mobile Combustion (UK DESNZ 2024 / ADEME 2024) ─────
# kgCO2e per native unit (well-to-tank excluded; direct combustion Scope 1)
FUEL_EMISSION_FACTORS: dict[FuelType, dict] = {
    FuelType.PETROL: {"unit": "litre", "kgco2e": 2.3144},
    FuelType.DIESEL: {"unit": "litre", "kgco2e": 2.6878},
    FuelType.NATURAL_GAS: {"unit": "m3", "kgco2e": 2.0227},
    FuelType.LPG: {"unit": "litre", "kgco2e": 1.5571},
    FuelType.COAL: {"unit": "kg", "kgco2e": 2.4114},
    FuelType.HEATING_OIL: {"unit": "litre", "kgco2e": 2.5401},
    FuelType.JET_FUEL: {"unit": "litre", "kgco2e": 2.5451},
    FuelType.WOOD_PELLETS: {"unit": "kg", "kgco2e": 0.0726},  # non-CO2 CH4/N2O biogenic combustion
}

# ── Scope 1: Fugitive Refrigerant Leakage (IPCC AR6 GWP100, kgCO2e per kg) ───
REFRIGERANT_GWP100: dict[str, float] = {
    "R-410A": 2256.0,   # Commercial HVAC / split AC (AR6)
    "R-134a": 1526.0,   # Automotive AC & chillers (AR6)
    "R-32": 771.0,      # Modern residential/commercial heat pumps & AC (AR6)
    "R-404A": 4728.0,   # Commercial refrigeration / supermarkets (AR6)
    "R-407C": 1908.0,   # Legacy HVAC (AR6)
    "R-290": 0.02,      # Natural propane refrigerant (ultra-low GWP)
    "CO2_R744": 1.0,    # Natural CO2 refrigerant
}

# ── Scope 2: National Grid Electricity Intensity (Ember / IEA 2024–2025) ─────
# kgCO2e per kWh (generation + lifecycle/T&D-aligned grid mix)
ELECTRICITY_FACTORS: dict[str, float] = {
    "NO": 0.0170,   # Norway (hydro)
    "SE": 0.0250,   # Sweden (hydro + nuclear + wind)
    "CH": 0.0290,   # Switzerland (hydro + nuclear)
    "FR": 0.0440,   # France (nuclear + renewables, RTE/Ember 2024)
    "BR": 0.0820,   # Brazil (hydro + wind/solar)
    "FI": 0.0680,   # Finland
    "AT": 0.0950,   # Austria
    "NZ": 0.0980,   # New Zealand
    "DK": 0.1120,   # Denmark
    "CA": 0.1180,   # Canada
    "ES": 0.1250,   # Spain
    "PT": 0.1320,   # Portugal
    "BE": 0.1450,   # Belgium
    "GB": 0.1620,   # United Kingdom (DESNZ 2024 + coal phase-out)
    "KE": 0.1150,   # Kenya (geothermal + hydro)
    "IE": 0.2480,   # Ireland
    "NL": 0.2520,   # Netherlands
    "IT": 0.2950,   # Italy
    "DE": 0.3440,   # Germany (UBA/Ember 2024)
    "US": 0.3690,   # United States (EPA eGRID / Ember 2024)
    "SG": 0.4080,   # Singapore
    "MX": 0.4220,   # Mexico
    "AR": 0.3560,   # Argentina
    "TR": 0.4310,   # Turkey
    "JP": 0.4480,   # Japan
    "KR": 0.4150,   # South Korea
    "EG": 0.4650,   # Egypt
    "AE": 0.4520,   # UAE
    "AU": 0.5100,   # Australia
    "NG": 0.4380,   # Nigeria
    "CN": 0.5600,   # China
    "SA": 0.5850,   # Saudi Arabia
    "MA": 0.5950,   # Morocco
    "PL": 0.6150,   # Poland
    "MG": 0.6400,   # Madagascar
    "ID": 0.6850,   # Indonesia
    "IN": 0.7080,   # India (CEA/Ember 2024)
    "ZA": 0.8900,   # South Africa
    "WORLD": 0.4450,  # Global average (Ember 2024/2025)
}

# Country metadata: ISO code -> (Display Name, Per-Capita tCO2e/yr GCP 2024, Electricity price USD/kWh)
COUNTRY_PROFILES: dict[str, dict] = {
    "FR": {"name": "France", "per_capita_tco2e": 8.9, "elec_usd_kwh": 0.27, "region": "EU"},
    "DE": {"name": "Germany", "per_capita_tco2e": 10.4, "elec_usd_kwh": 0.40, "region": "EU"},
    "GB": {"name": "United Kingdom", "per_capita_tco2e": 8.2, "elec_usd_kwh": 0.31, "region": "UK"},
    "NO": {"name": "Norway", "per_capita_tco2e": 9.8, "elec_usd_kwh": 0.16, "region": "EEA"},
    "SE": {"name": "Sweden", "per_capita_tco2e": 7.6, "elec_usd_kwh": 0.21, "region": "EU"},
    "CH": {"name": "Switzerland", "per_capita_tco2e": 11.2, "elec_usd_kwh": 0.34, "region": "Europe"},
    "ES": {"name": "Spain", "per_capita_tco2e": 7.4, "elec_usd_kwh": 0.24, "region": "EU"},
    "IT": {"name": "Italy", "per_capita_tco2e": 7.8, "elec_usd_kwh": 0.32, "region": "EU"},
    "NL": {"name": "Netherlands", "per_capita_tco2e": 10.8, "elec_usd_kwh": 0.33, "region": "EU"},
    "BE": {"name": "Belgium", "per_capita_tco2e": 10.6, "elec_usd_kwh": 0.34, "region": "EU"},
    "PL": {"name": "Poland", "per_capita_tco2e": 9.3, "elec_usd_kwh": 0.24, "region": "EU"},
    "AT": {"name": "Austria", "per_capita_tco2e": 9.5, "elec_usd_kwh": 0.30, "region": "EU"},
    "PT": {"name": "Portugal", "per_capita_tco2e": 6.4, "elec_usd_kwh": 0.25, "region": "EU"},
    "IE": {"name": "Ireland", "per_capita_tco2e": 11.4, "elec_usd_kwh": 0.39, "region": "EU"},
    "DK": {"name": "Denmark", "per_capita_tco2e": 8.8, "elec_usd_kwh": 0.38, "region": "EU"},
    "FI": {"name": "Finland", "per_capita_tco2e": 9.6, "elec_usd_kwh": 0.20, "region": "EU"},
    "US": {"name": "United States", "per_capita_tco2e": 16.5, "elec_usd_kwh": 0.17, "region": "US"},
    "CA": {"name": "Canada", "per_capita_tco2e": 15.8, "elec_usd_kwh": 0.13, "region": "NA"},
    "MX": {"name": "Mexico", "per_capita_tco2e": 4.9, "elec_usd_kwh": 0.11, "region": "LATAM"},
    "BR": {"name": "Brazil", "per_capita_tco2e": 4.8, "elec_usd_kwh": 0.17, "region": "LATAM"},
    "AR": {"name": "Argentina", "per_capita_tco2e": 5.5, "elec_usd_kwh": 0.08, "region": "LATAM"},
    "CN": {"name": "China", "per_capita_tco2e": 8.9, "elec_usd_kwh": 0.08, "region": "APAC"},
    "IN": {"name": "India", "per_capita_tco2e": 2.4, "elec_usd_kwh": 0.09, "region": "APAC"},
    "JP": {"name": "Japan", "per_capita_tco2e": 9.4, "elec_usd_kwh": 0.24, "region": "APAC"},
    "KR": {"name": "South Korea", "per_capita_tco2e": 12.6, "elec_usd_kwh": 0.12, "region": "APAC"},
    "AU": {"name": "Australia", "per_capita_tco2e": 16.2, "elec_usd_kwh": 0.24, "region": "APAC"},
    "NZ": {"name": "New Zealand", "per_capita_tco2e": 11.0, "elec_usd_kwh": 0.21, "region": "APAC"},
    "SG": {"name": "Singapore", "per_capita_tco2e": 11.8, "elec_usd_kwh": 0.24, "region": "APAC"},
    "ID": {"name": "Indonesia", "per_capita_tco2e": 3.4, "elec_usd_kwh": 0.10, "region": "APAC"},
    "ZA": {"name": "South Africa", "per_capita_tco2e": 7.2, "elec_usd_kwh": 0.16, "region": "Africa"},
    "MA": {"name": "Morocco", "per_capita_tco2e": 2.4, "elec_usd_kwh": 0.13, "region": "Africa"},
    "EG": {"name": "Egypt", "per_capita_tco2e": 2.9, "elec_usd_kwh": 0.04, "region": "Africa"},
    "KE": {"name": "Kenya", "per_capita_tco2e": 1.1, "elec_usd_kwh": 0.20, "region": "Africa"},
    "NG": {"name": "Nigeria", "per_capita_tco2e": 1.2, "elec_usd_kwh": 0.06, "region": "Africa"},
    "MG": {"name": "Madagascar", "per_capita_tco2e": 0.8, "elec_usd_kwh": 0.14, "region": "Africa"},
    "AE": {"name": "United Arab Emirates", "per_capita_tco2e": 21.8, "elec_usd_kwh": 0.08, "region": "MENA"},
    "SA": {"name": "Saudi Arabia", "per_capita_tco2e": 18.7, "elec_usd_kwh": 0.05, "region": "MENA"},
    "TR": {"name": "Turkey", "per_capita_tco2e": 6.1, "elec_usd_kwh": 0.09, "region": "EMEA"},
    "WORLD": {"name": "World average", "per_capita_tco2e": 6.3, "elec_usd_kwh": 0.16, "region": "Global"},
}

# ── Scope 3: Aviation (UK DESNZ 2024, kgCO2e / passenger-km WITH RF ×1.9) ────
FLIGHT_FACTORS: dict[FlightHaul, dict[FlightClass, float]] = {
    FlightHaul.DOMESTIC: {
        FlightClass.ECONOMY: 0.2726,
        FlightClass.PREMIUM_ECONOMY: 0.3544,
        FlightClass.BUSINESS: 0.4089,
        FlightClass.FIRST: 0.5452,
    },
    FlightHaul.SHORT: {
        FlightClass.ECONOMY: 0.1859,
        FlightClass.PREMIUM_ECONOMY: 0.2417,
        FlightClass.BUSINESS: 0.2789,
        FlightClass.FIRST: 0.3718,
    },
    FlightHaul.MEDIUM: {
        FlightClass.ECONOMY: 0.1650,
        FlightClass.PREMIUM_ECONOMY: 0.2475,
        FlightClass.BUSINESS: 0.3300,
        FlightClass.FIRST: 0.4950,
    },
    FlightHaul.LONG: {
        FlightClass.ECONOMY: 0.1479,
        FlightClass.PREMIUM_ECONOMY: 0.2366,
        FlightClass.BUSINESS: 0.4289,
        FlightClass.FIRST: 0.5915,
    },
}

# ── Transport & Freight (UK DESNZ 2024 / ADEME 2024) ─────────────────────────
# Passenger vehicles: kgCO2e per vehicle-km (divided by occupancy)
# Public transit: kgCO2e per passenger-km
# Freight: kgCO2e per tonne-km
TRANSPORT_FACTORS: dict[str, float] = {
    "car_petrol_small": 0.1431,
    "car_petrol_medium": 0.1818,
    "car_petrol_large": 0.2685,
    "car_diesel_small": 0.1372,
    "car_diesel_medium": 0.1658,
    "car_diesel_large": 0.2074,
    "car_hybrid": 0.1195,
    "car_electric": 0.0470,       # EU/global avg lifecycle electricity charging
    "van_diesel": 0.2463,
    "motorcycle": 0.1137,
    "ebike_scooter": 0.0110,
    "bus": 0.0965,                # UK DESNZ 2024 local bus per passenger-km
    "coach": 0.0272,              # Long-distance coach per passenger-km
    "train_intercity": 0.0355,
    "train_tgv": 0.0029,          # High-speed electric rail (low-carbon grid)
    "metro": 0.0278,              # Global/EU metro average
    "ferry": 0.1128,
    "cargo_truck_full": 0.1069,   # HGV per tonne-km
    "cargo_rail": 0.0278,         # Rail freight per tonne-km
    "cargo_ship": 0.0161,         # Container ship per tonne-km
    "cargo_air": 0.6020,          # Air freight per tonne-km (with RF)
}

# Vehicles belonging to Scope 3 (public transit / non-owned) vs Scope 1 (owned fleet default)
PUBLIC_TRANSIT_MODES = {"bus", "coach", "train_intercity", "train_tgv", "metro", "ferry", "ebike_scooter"}

# ── Cloud Compute (CCF 2024 / Provider Disclosures 2024) ─────────────────────
CLOUD_FACTORS: dict[CloudProvider, dict] = {
    CloudProvider.AWS: {"pue": 1.15, "grid_intensity": 0.305, "renewable_pct": 0.90},
    CloudProvider.GCP: {"pue": 1.09, "grid_intensity": 0.200, "renewable_pct": 0.95},
    CloudProvider.AZURE: {"pue": 1.16, "grid_intensity": 0.280, "renewable_pct": 0.85},
    CloudProvider.GENERIC: {"pue": 1.55, "grid_intensity": 0.445, "renewable_pct": 0.30},
}

SERVER_TDP_WATTS: dict[str, float] = {
    "cpu_only": 150.0,
    "gpu_t4": 70.0,
    "gpu_v100": 250.0,
    "gpu_a100": 400.0,
    "gpu_h100": 700.0,
}

# ── Waste (UK DESNZ 2024 / ADEME 2024, kgCO2e per kg) ────────────────────────
WASTE_FACTORS: dict[str, float] = {
    "mixed": 0.4970,
    "paper": 1.0420,
    "food": 0.6270,
    "plastic": 1.5800,
    "electronic": 6.4000,
    "glass": 0.0210,
    "metal": 0.0480,
    "compost": 0.0100,
    "recycled": 0.0213,
}

# ── Scope 3 Cat 1: Spend-Based EEIO Factors (kgCO2e per USD, USEEIO/Exiobase 2024) ─
SPEND_EEIO_FACTORS: dict[str, dict] = {
    "it_hardware": {"label": "IT Hardware & Electronics", "kgco2e_per_usd": 0.42},
    "software_saas": {"label": "Software, Cloud & SaaS", "kgco2e_per_usd": 0.14},
    "professional_services": {"label": "Consulting, Legal & Finance", "kgco2e_per_usd": 0.11},
    "manufacturing_metals": {"label": "Metals, Steel & Industrial Materials", "kgco2e_per_usd": 1.15},
    "plastics_chemicals": {"label": "Chemicals, Plastics & Packaging", "kgco2e_per_usd": 0.88},
    "construction": {"label": "Construction & Facilities CapEx", "kgco2e_per_usd": 0.64},
    "food_catering": {"label": "Food, Catering & Hospitality", "kgco2e_per_usd": 0.72},
    "logistics_courier": {"label": "Logistics, Shipping & Couriers", "kgco2e_per_usd": 0.58},
    "office_supplies": {"label": "Office Supplies & Furniture", "kgco2e_per_usd": 0.34},
    "marketing_events": {"label": "Marketing, Print & Events", "kgco2e_per_usd": 0.24},
}

# ── Diet / Food (Poore & Nemecek / OWID / ADEME 2024, kgCO2e per adult/year) ─
DIET_FACTORS_KG_PER_YEAR: dict[str, dict] = {
    "vegan": {"label": "Plant-based / Vegan", "kgco2e": 1050.0, "annual_cost_delta_usd": -450},
    "vegetarian": {"label": "Vegetarian", "kgco2e": 1390.0, "annual_cost_delta_usd": -320},
    "pescatarian": {"label": "Pescatarian", "kgco2e": 1580.0, "annual_cost_delta_usd": -150},
    "low_meat": {"label": "Flexitarian (meat 1–2×/wk)", "kgco2e": 1850.0, "annual_cost_delta_usd": -220},
    "average_meat": {"label": "Mixed diet (meat 3–5×/wk)", "kgco2e": 2450.0, "annual_cost_delta_usd": 0},
    "high_meat": {"label": "High meat (daily red meat)", "kgco2e": 3300.0, "annual_cost_delta_usd": 420},
}

# ── Goods & Lifestyle Baseline (ADEME 2024, kgCO2e per adult-equivalent/yr) ──
LIFESTYLE_GOODS_KG_PER_YEAR: dict[str, dict] = {
    "minimalist": {"label": "Minimalist / mostly second-hand", "kgco2e": 750.0},
    "moderate": {"label": "Balanced / average shopping", "kgco2e": 1550.0},
    "frequent": {"label": "Frequent tech, fashion & deliveries", "kgco2e": 2850.0},
}

# ── Family Age-Bracket Equivalence Weights (Energy + Food + Goods + Mobility) ─
# Based on OECD equivalence + ADEME household consumption studies
AGE_BRACKET_WEIGHTS: dict[str, dict] = {
    "adult": {"label": "Adults (18+)", "weight": 1.00, "food_w": 1.00, "energy_w": 0.70, "goods_w": 1.00},
    "teen_13_17": {"label": "Teens (13–17)", "weight": 0.85, "food_w": 0.95, "energy_w": 0.75, "goods_w": 0.90},
    "child_6_12": {"label": "School-age (6–12)", "weight": 0.60, "food_w": 0.65, "energy_w": 0.50, "goods_w": 0.65},
    "toddler_0_5": {"label": "Toddlers (0–5)", "weight": 0.35, "food_w": 0.35, "energy_w": 0.40, "goods_w": 0.45},
}

# ── Corporate Sector Benchmarks (tCO2e per employee/year, CDP/SBTi 2024) ─────
SECTOR_BENCHMARKS_TCO2E_PER_EMP: dict[str, float] = {
    "Technology": 4.5,
    "Finance": 3.8,
    "Services": 5.2,
    "Healthcare": 9.5,
    "Retail": 11.0,
    "Construction": 18.5,
    "Transport": 28.0,
    "Manufacturing": 24.0,
    "Energy": 45.0,
    "Agriculture": 22.0,
    "Other": 10.0,
}

# ── International Benchmarks & Carbon Pricing (2024–2025) ────────────────────
PARIS_15C_PER_PERSON_KG = 2500.0          # IPCC SR1.5 2050 per-capita target (~2.0–2.5 tCO2e/yr)
SBTI_ANNUAL_REDUCTION_PCT = 4.2           # SBTi 1.5°C absolute contraction rate
EU_ETS_CARBON_PRICE_USD_PER_T = 75.0      # 2024–2025 EU ETS avg (~€68–72/t ≈ $75/t)
SHADOW_CARBON_PRICE_2030_USD = 130.0      # IEA Net Zero / World Bank 2030 shadow price
