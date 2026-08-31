"""NEXUS Domain Enumerations.

All enums used across domain models. Import from here, not from individual modules.
"""

from enum import Enum, auto


class AssetType(str, Enum):
    """Top-level infrastructure asset classification."""

    POWER_PLANT = "power_plant"
    COAL_MINE = "coal_mine"
    TRANSPORT_ROUTE = "transport_route"
    RAIL_SEGMENT = "rail_segment"
    ROAD_SEGMENT = "road_segment"
    SUBSTATION = "substation"
    TRANSMISSION_LINE = "transmission_line"
    GEOGRAPHIC_REGION = "geographic_region"


class PlantType(str, Enum):
    """Power generation technology type."""

    THERMAL_COAL = "thermal_coal"
    THERMAL_GAS = "thermal_gas"
    THERMAL_OIL = "thermal_oil"
    HYDRO = "hydro"
    NUCLEAR = "nuclear"
    SOLAR = "solar"
    WIND = "wind"
    OTHER = "other"


class RiskClass(str, Enum):
    """Risk classification levels for predictions.

    Thresholds are modeling assumptions documented in MODEL_CARD.md.
    Not verified against CEA operational thresholds.
    """

    LOW = "LOW"           # risk_probability < 0.30
    MEDIUM = "MEDIUM"     # 0.30 <= risk_probability < 0.60
    HIGH = "HIGH"         # 0.60 <= risk_probability < 0.80
    CRITICAL = "CRITICAL" # risk_probability >= 0.80


class SourceType(str, Enum):
    """Classification of external data sources."""

    GOVERNMENT_API = "government_api"
    WEATHER_API = "weather_api"
    SATELLITE = "satellite"
    STATIC_DATASET = "static_dataset"
    NEWS_FEED = "news_feed"
    RAIL_API = "rail_api"
    FIXTURE = "fixture"  # synthetic/demo data — always is_synthetic=True


class DisruptionType(str, Enum):
    """Types of infrastructure disruption events."""

    FLOOD = "flood"
    CYCLONE = "cyclone"
    LANDSLIDE = "landslide"
    TRACK_DAMAGE = "track_damage"
    ROAD_BLOCKAGE = "road_blockage"
    STRIKE = "strike"
    EQUIPMENT_FAILURE = "equipment_failure"
    COAL_SHORTAGE = "coal_shortage"
    GRID_FAULT = "grid_fault"
    OTHER = "other"


class TransportMode(str, Enum):
    """Mode of freight transport."""

    RAIL = "rail"
    ROAD = "road"
    WATERWAY = "waterway"
    CONVEYOR = "conveyor"


class DataQualityFlag(str, Enum):
    """Per-record data quality status."""

    OK = "OK"
    MISSING = "MISSING"       # Required field is null
    OUTLIER = "OUTLIER"       # Value outside valid range
    STALE = "STALE"           # Freshness threshold exceeded
    DUPLICATE = "DUPLICATE"   # Duplicate of existing record
    SCHEMA_VIOLATION = "SCHEMA_VIOLATION"  # Type or constraint failure


class LeakageRisk(str, Enum):
    """Temporal leakage risk classification for features.

    See wiki/concepts/temporal-leakage.md for definitions.
    """

    LOW = "LOW"       # Feature uses only lagged or historical aggregates
    MEDIUM = "MEDIUM" # Feature uses rolling windows that could theoretically leak
    HIGH = "HIGH"     # Feature requires careful point-in-time gating
