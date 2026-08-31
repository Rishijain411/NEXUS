"""NEXUS Fixture Data Generator.

Generates realistic synthetic fixture data for Indian thermal power plants.
All fixture records have is_synthetic=True in their provenance (INV-003).

Fixture data covers:
  - 30 Indian thermal power plants
  - 2 years of daily observations (2022-01-01 to 2023-12-31)
  - 5 simulated disruption events with realistic rainfall -> coal shortage patterns
  - Real Indian state names and realistic lat/lon coordinates
"""

from __future__ import annotations

import random
import math
from datetime import date, datetime, timedelta, timezone
from typing import Any

# Seed for reproducibility — fixture data must be deterministic
FIXTURE_SEED = 42

# ─────────────────────────────────────────────────────────────────
# Plant Registry — 30 Indian Thermal Power Plants
# ─────────────────────────────────────────────────────────────────

FIXTURE_PLANTS = [
    {
        "id": f"plant-{i:04d}",
        "source_id": src,
        "name": name,
        "state": state,
        "district": district,
        "installed_capacity_mw": cap,
        "latitude": lat,
        "longitude": lon,
        "owner": owner,
        "normative_stock_days": 30.0,
        "critical_stock_threshold_days": 7.0,
    }
    for i, (src, name, state, district, cap, lat, lon, owner) in enumerate([
        ("NTPC_VINDHYACHAL",  "NTPC Vindhyachal STPS",      "Madhya Pradesh",  "Singrauli",   4760, 24.11, 82.67, "NTPC"),
        ("NTPC_RIHAND",       "NTPC Rihand STPS",           "Uttar Pradesh",   "Sonbhadra",   3000, 24.02, 82.97, "NTPC"),
        ("NTPC_SIPAT",        "NTPC Sipat STPS",            "Chhattisgarh",    "Bilaspur",    2980, 22.10, 82.20, "NTPC"),
        ("NTPC_KORBA",        "NTPC Korba STPS",            "Chhattisgarh",    "Korba",       2100, 22.36, 82.70, "NTPC"),
        ("NTPC_TALCHER_KANI", "NTPC Talcher Kaniha STPS",   "Odisha",          "Angul",       3000, 20.83, 85.18, "NTPC"),
        ("NTPC_FARAKKA",      "NTPC Farakka STPS",          "West Bengal",     "Murshidabad", 2100, 24.78, 87.92, "NTPC"),
        ("NTPC_RAMAGUNDAM",   "NTPC Ramagundam STPS",       "Telangana",       "Peddapalli",  2600, 18.78, 79.47, "NTPC"),
        ("NTPC_SIMHADRI",     "NTPC Simhadri STPS",         "Andhra Pradesh",  "Visakhapatnam", 2000, 17.75, 83.24, "NTPC"),
        ("NTPC_VALLUR",       "NTPC Vallur STPS",           "Tamil Nadu",      "Tiruvallur",  3000, 13.18, 79.96, "NTPC"),
        ("NTPC_BARH",         "NTPC Barh STPS",             "Bihar",           "Patna",       1980, 25.48, 85.71, "NTPC"),
        ("MAHAGENCO_KORADI",  "MAHAGENCO Koradi TPS",       "Maharashtra",     "Nagpur",      2100, 21.20, 79.12, "MAHAGENCO"),
        ("MAHAGENCO_BHUSAWAL","MAHAGENCO Bhusawal TPS",     "Maharashtra",     "Jalgaon",     1210, 21.04, 75.79, "MAHAGENCO"),
        ("MAHAGENCO_NASHIK",  "MAHAGENCO Nashik TPS",       "Maharashtra",     "Nashik",       910, 19.98, 73.83, "MAHAGENCO"),
        ("MAHAGENCO_PARLI",   "MAHAGENCO Parli TPS",        "Maharashtra",     "Beed",        1380, 18.85, 76.57, "MAHAGENCO"),
        ("RRVUNL_SURATGARH",  "RRVUNL Suratgarh STPS",      "Rajasthan",       "Ganganagar",  1500, 29.32, 73.91, "RRVUNL"),
        ("RRVUNL_CHHABRA",    "RRVUNL Chhabra TPS",         "Rajasthan",       "Baran",       1000, 24.65, 76.85, "RRVUNL"),
        ("RRVUNL_KALISINDH",  "RRVUNL Kalisindh TPS",       "Rajasthan",       "Jhalawar",    1200, 23.89, 76.26, "RRVUNL"),
        ("APGENCO_RAYALASEEMA","APGENCO Rayalaseema TPS",   "Andhra Pradesh",  "Kurnool",     1650, 15.38, 78.05, "APGENCO"),
        ("TNEB_ENNORE",       "TANGEDCO Ennore TPS",        "Tamil Nadu",      "Chennai",      900, 13.22, 80.30, "TANGEDCO"),
        ("WBPDCL_MEJIA",      "WBPDCL Mejia TPS",           "West Bengal",     "Bankura",     2340, 23.53, 87.02, "WBPDCL"),
        ("WBPDCL_SAGARDIGHI", "WBPDCL Sagardighi TPS",      "West Bengal",     "Murshidabad", 1200, 24.08, 88.28, "WBPDCL"),
        ("JSEB_PATRATU",      "JSEB Patratu TPS",           "Jharkhand",       "Ramgarh",      840, 23.65, 85.27, "JSEB"),
        ("CSEB_HASDEO_BANGO", "CSEB Hasdeo Bango TPS",      "Chhattisgarh",    "Korba",       1740, 22.47, 82.61, "CSEB"),
        ("KPCL_RAICHUR",      "KPCL Raichur TPS",           "Karnataka",       "Raichur",     1720, 16.18, 77.35, "KPCL"),
        ("KPCL_BELLARY",      "KPCL Bellary TPS",           "Karnataka",       "Ballari",     1000, 15.14, 76.94, "KPCL"),
        ("GSECL_WANAKBORI",   "GSECL Wanakbori TPS",        "Gujarat",         "Kheda",       1470, 22.89, 73.42, "GSECL"),
        ("GSECL_GANDHINAGAR", "GSECL Gandhinagar TPS",      "Gujarat",         "Gandhinagar",  870, 23.22, 72.68, "GSECL"),
        ("UPRVUNL_OBRA",      "UPRVUNL Obra TPS",            "Uttar Pradesh",   "Sonbhadra",   1082, 24.43, 83.07, "UPRVUNL"),
        ("UPRVUNL_ANPARA",    "UPRVUNL Anpara TPS",          "Uttar Pradesh",   "Sonbhadra",   2630, 24.22, 82.78, "UPRVUNL"),
        ("NTPC_TALCHER_TH",   "NTPC Talcher Thermal STPS",  "Odisha",          "Angul",        460, 20.93, 85.23, "NTPC"),
    ], start=0)
]

# ─────────────────────────────────────────────────────────────────
# Disruption Scenarios
# ─────────────────────────────────────────────────────────────────

# 5 simulated disruption events — each causes a realistic coal stock decline
DISRUPTION_SCENARIOS = [
    {
        "id": "DISR-001",
        "type": "FLOOD",
        "start_date": date(2022, 7, 18),
        "end_date": date(2022, 7, 25),
        "affected_plant_ids": ["plant-0004", "plant-0005"],  # Talcher, Farakka
        "severity": 0.80,
        "description": "Heavy monsoon flooding disrupted rail freight in Eastern India. "
                       "Odisha and West Bengal plants saw 7-day coal delivery interruption.",
        "rainfall_peak_mm_day": 180.0,
        "stock_days_decline_per_day": 1.8,  # Faster stock decline during disruption
    },
    {
        "id": "DISR-002",
        "type": "CYCLONE",
        "start_date": date(2022, 10, 10),
        "end_date": date(2022, 10, 16),
        "affected_plant_ids": ["plant-0007", "plant-0018"],  # Simhadri, Ennore
        "severity": 0.90,
        "description": "Cyclone Sitrang disrupted coal unloading at Visakhapatnam port. "
                       "Coastal plants in AP and TN faced coal supply emergency.",
        "rainfall_peak_mm_day": 250.0,
        "stock_days_decline_per_day": 2.2,
    },
    {
        "id": "DISR-003",
        "type": "TRACK_DAMAGE",
        "start_date": date(2022, 8, 5),
        "end_date": date(2022, 8, 12),
        "affected_plant_ids": ["plant-0000", "plant-0001", "plant-0028"],
        "severity": 0.65,
        "description": "Track wash-away on Singrauli–Varanasi freight corridor. "
                       "NTPC Vindhyachal and Rihand partially affected.",
        "rainfall_peak_mm_day": 120.0,
        "stock_days_decline_per_day": 1.2,
    },
    {
        "id": "DISR-004",
        "type": "STRIKE",
        "start_date": date(2023, 3, 22),
        "end_date": date(2023, 3, 27),
        "affected_plant_ids": ["plant-0010", "plant-0011", "plant-0012"],
        "severity": 0.50,
        "description": "Transport worker strike in Maharashtra halted coal truck movement. "
                       "MAHAGENCO plants used rail buffers but stock declined.",
        "rainfall_peak_mm_day": 0.0,
        "stock_days_decline_per_day": 0.8,
    },
    {
        "id": "DISR-005",
        "type": "FLOOD",
        "start_date": date(2023, 9, 2),
        "end_date": date(2023, 9, 10),
        "affected_plant_ids": ["plant-0019", "plant-0020"],
        "severity": 0.75,
        "description": "Heavy rainfall in Bengal caused waterlogging at Mejia and Sagardighi. "
                       "Rail movement impacted for 8 days.",
        "rainfall_peak_mm_day": 160.0,
        "stock_days_decline_per_day": 1.5,
    },
]


def generate_coal_stock_records(
    start_date: date = date(2022, 1, 1),
    end_date: date = date(2023, 12, 31),
) -> list[dict[str, Any]]:
    """Generate daily coal stock observations for all fixture plants.

    Simulates realistic stock dynamics:
    - Normal consumption: ~0.9–1.1 days of stock consumed per day
    - Deliveries: 2–3 rakes every 3–5 days restoring 8–12 days of stock
    - During disruptions: deliveries stop, consumption continues

    All records include is_synthetic=True in provenance.
    """
    rng = random.Random(FIXTURE_SEED)
    records: list[dict[str, Any]] = []

    for plant in FIXTURE_PLANTS:
        plant_id = plant["id"]
        capacity_mw = plant["installed_capacity_mw"]
        # Daily coal consumption: ~0.38 kg/kWh × capacity_mw × PLF × 24h → tonnes/day
        # Typical PLF for Indian thermal plants: ~65–80%
        # Using 0.38 kg/kWh × 24h × 0.72 PLF × capacity_mw = capacity_mw × 6.57 tonnes/day
        # Example: 4760 MW × 6.57 = 31,273 t/day → 30 days stock = 938,000 tonnes
        daily_consumption_t = capacity_mw * 6.57
        daily_consumption_t *= rng.uniform(0.85, 1.05)  # Plant-specific variation

        # Initial stock: 18–28 days
        stock_days = rng.uniform(18.0, 28.0)
        stock_t = stock_days * daily_consumption_t

        # Track disruptions for this plant
        plant_disruptions = [
            d for d in DISRUPTION_SCENARIOS if plant_id in d["affected_plant_ids"]
        ]

        current_date = start_date
        delivery_countdown = rng.randint(1, 3)

        while current_date <= end_date:
            # Check if this plant is under disruption today
            active_disruption = None
            for disr in plant_disruptions:
                if disr["start_date"] <= current_date <= disr["end_date"]:
                    active_disruption = disr
                    break

            # Consumption: seasonal variations + small daily noise
            seasonal_factor = 1.0 + 0.12 * math.sin((current_date.month - 5) * math.pi / 6)
            daily_consumption = daily_consumption_t * seasonal_factor * rng.uniform(0.95, 1.05)

            # Random small supply squeeze (independent of major disruptions)
            is_squeeze = rng.random() < 0.03

            # Deliveries
            if active_disruption:
                # Disruption: zero or near-zero delivery
                delivery_amount = 0.0
                delivery_countdown = rng.randint(3, 5)
            elif is_squeeze:
                delivery_amount = 0.0
            else:
                delivery_countdown -= 1
                if delivery_countdown <= 0:
                    # Replenish based on how far below target stock (22 days) the plant is
                    target_stock_days = 22.0
                    deficit_days = max(1.0, target_stock_days - stock_days + rng.uniform(1.0, 3.0))
                    # Batch delivery of 2-5 days worth of coal
                    delivery_days = min(deficit_days, rng.uniform(2.5, 5.0))
                    delivery_amount = daily_consumption_t * delivery_days
                    delivery_countdown = rng.randint(2, 4)
                else:
                    delivery_amount = 0.0

            # Update stock
            stock_t = max(0.0, stock_t + delivery_amount - daily_consumption)
            stock_days = stock_t / daily_consumption_t if daily_consumption_t > 0 else 0.0

            # Build record
            report_dt = datetime(
                current_date.year, current_date.month, current_date.day,
                0, 0, 0, tzinfo=timezone.utc
            )
            records.append({
                "plant_id": plant_id,
                "plant_name": plant["name"],
                "source_id": f"{plant['source_id']}-{current_date.isoformat()}",
                "report_date": current_date.isoformat(),
                "report_date_utc": report_dt.isoformat(),
                "coal_stock_mt": round(stock_t, 1),
                "coal_stock_days": round(stock_days, 2),
                "coal_receipt_mt": round(delivery_amount, 1),
                "avg_daily_consumption_mt": round(daily_consumption_t, 1),
                "normative_stock_days": plant["normative_stock_days"],
                "under_disruption": active_disruption is not None,
                "disruption_id": active_disruption["id"] if active_disruption else None,
                "is_synthetic": True,  # INV-003
                "source_timezone": "Asia/Kolkata",
                "data_mode": "fixture",  # INV-003
            })

            current_date += timedelta(days=1)

    return records


def generate_weather_records(
    start_date: date = date(2022, 1, 1),
    end_date: date = date(2023, 12, 31),
) -> list[dict[str, Any]]:
    """Generate daily weather observations co-located with plants.

    Simulates:
    - Monsoon pattern (Jun–Sep): heavy rainfall in eastern/central India
    - Disruption events: extreme rainfall during disruption periods
    - All values are climatologically plausible for India
    """
    rng = random.Random(FIXTURE_SEED + 100)
    records: list[dict[str, Any]] = []

    # Plant-level disruption lookup
    disruption_by_plant: dict[str, list[dict[str, Any]]] = {}
    for d in DISRUPTION_SCENARIOS:
        for pid in d["affected_plant_ids"]:
            disruption_by_plant.setdefault(pid, []).append(d)

    for plant in FIXTURE_PLANTS:
        plant_id = plant["id"]
        lat = plant["latitude"]
        lon = plant["longitude"]
        # Monsoon intensity varies by region (eastern India gets more)
        monsoon_intensity = 0.5 + (lon - 68) / (98 - 68) * 0.8

        current_date = start_date
        while current_date <= end_date:
            month = current_date.month

            # Base monsoon pattern
            is_monsoon = 6 <= month <= 9
            is_pre_monsoon = month in (4, 5)
            is_winter = month in (11, 12, 1, 2)

            if is_monsoon:
                base_rainfall = rng.expovariate(1.0 / (15.0 * monsoon_intensity))
                base_temp = rng.uniform(24.0, 32.0)
                base_humidity = rng.uniform(70.0, 95.0)
            elif is_pre_monsoon:
                base_rainfall = max(0.0, rng.gauss(5.0, 8.0))
                base_temp = rng.uniform(30.0, 42.0)
                base_humidity = rng.uniform(30.0, 55.0)
            elif is_winter:
                base_rainfall = max(0.0, rng.gauss(1.0, 3.0))
                base_temp = rng.uniform(10.0, 22.0)
                base_humidity = rng.uniform(40.0, 70.0)
            else:
                base_rainfall = max(0.0, rng.gauss(8.0, 12.0))
                base_temp = rng.uniform(20.0, 30.0)
                base_humidity = rng.uniform(55.0, 80.0)

            # Boost rainfall during active disruptions
            active_disruption = None
            for d in disruption_by_plant.get(plant_id, []):
                if d["start_date"] <= current_date <= d["end_date"]:
                    active_disruption = d
                    break

            if active_disruption and active_disruption["type"] in ("FLOOD", "CYCLONE"):
                # Days since disruption start — peak mid-disruption
                days_in = (current_date - active_disruption["start_date"]).days
                dur = (active_disruption["end_date"] - active_disruption["start_date"]).days
                # Triangular peak
                peak_factor = 1.0 - abs(days_in / (dur / 2) - 1.0)
                rainfall_boost = active_disruption["rainfall_peak_mm_day"] * max(0, peak_factor)
                base_rainfall = min(300.0, base_rainfall + rainfall_boost)
                base_temp = min(base_temp, 26.0)  # Cool during heavy rain
                base_humidity = min(99.0, base_humidity + 15.0)

            obs_dt = datetime(
                current_date.year, current_date.month, current_date.day,
                8, 30, 0, tzinfo=timezone.utc
            )  # ~8:30 UTC = ~14:00 IST observation time

            records.append({
                "station_id": f"WS-{plant_id}",
                "plant_id": plant_id,
                "latitude": lat,
                "longitude": lon,
                "observation_timestamp": obs_dt.isoformat(),
                "observation_date": current_date.isoformat(),
                "rainfall_mm": round(max(0.0, base_rainfall), 1),
                "temperature_c": round(base_temp, 1),
                "wind_speed_ms": round(max(0.0, rng.gauss(3.5, 1.5)), 1),
                "humidity_pct": round(min(100.0, max(0.0, base_humidity)), 1),
                "is_synthetic": True,  # INV-003
                "source_timezone": "Asia/Kolkata",
                "data_mode": "fixture",  # INV-003
            })

            current_date += timedelta(days=1)

    return records


def generate_plant_registry() -> list[dict[str, Any]]:
    """Generate the static plant registry fixture.

    Returns the 30 plant metadata records with provenance.
    """
    return [
        {
            **plant,
            "is_synthetic": True,  # INV-003
            "data_mode": "fixture",
            "source_name": "plant_registry_fixture",
        }
        for plant in FIXTURE_PLANTS
    ]


def generate_disruption_events() -> list[dict[str, Any]]:
    """Return the 5 disruption event records."""
    return [
        {
            **d,
            "start_date": d["start_date"].isoformat(),
            "end_date": d["end_date"].isoformat(),
            "is_synthetic": True,  # INV-003
            "data_mode": "fixture",
        }
        for d in DISRUPTION_SCENARIOS
    ]
