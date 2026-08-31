"""NEXUS Domain Models package.

All domain entities for the NEXUS Critical Infrastructure Resilience OS.
No database dependencies. Pure Pydantic v2 models.
"""

from nexus.domain.enums import (
    AssetType,
    PlantType,
    RiskClass,
    SourceType,
    DisruptionType,
    TransportMode,
    DataQualityFlag,
    LeakageRisk,
)
from nexus.domain.base import (
    Asset,
    ProvenanceMetadata,
    DataSource,
    GeographicRegion,
    GeoPoint,
)
from nexus.domain.assets import (
    PowerPlant,
    CoalMine,
    TransportRoute,
    RailSegment,
    RoadSegment,
)
from nexus.domain.observations import (
    WeatherObservation,
    FuelInventoryObservation,
    FuelDeliveryObservation,
    PowerGenerationObservation,
    DisruptionEvent,
)
from nexus.domain.predictions import (
    FactorContribution,
    Prediction,
)

__all__ = [
    # Enums
    "AssetType",
    "PlantType",
    "RiskClass",
    "SourceType",
    "DisruptionType",
    "TransportMode",
    "DataQualityFlag",
    "LeakageRisk",
    # Base
    "Asset",
    "ProvenanceMetadata",
    "DataSource",
    "GeographicRegion",
    "GeoPoint",
    # Assets
    "PowerPlant",
    "CoalMine",
    "TransportRoute",
    "RailSegment",
    "RoadSegment",
    # Observations
    "WeatherObservation",
    "FuelInventoryObservation",
    "FuelDeliveryObservation",
    "PowerGenerationObservation",
    "DisruptionEvent",
    # Predictions
    "FactorContribution",
    "Prediction",
]
