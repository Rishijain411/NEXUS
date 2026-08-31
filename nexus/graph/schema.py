"""NEXUS Infrastructure Graph Schema.

Pydantic v2 models for graph nodes and edges in the infrastructure
dependency graph. All models enforce INV-004 (UTC timestamps) and
INV-003 (synthetic data labeling).

Node types represent physical infrastructure assets.
Edge types represent dependency/supply relationships.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ─────────────────────────────────────────────────────────────────
# Enumerations
# ─────────────────────────────────────────────────────────────────


class NodeType(str, Enum):
    """Infrastructure graph node types."""

    POWER_PLANT = "power_plant"
    COAL_MINE = "coal_mine"
    RAIL_SEGMENT = "rail_segment"
    ROAD_SEGMENT = "road_segment"
    TRANSPORT_HUB = "transport_hub"
    GRID_REGION = "grid_region"
    LOAD_CENTER = "load_center"
    WEATHER_HAZARD = "weather_hazard"


class RelationshipType(str, Enum):
    """Infrastructure graph edge/relationship types."""

    SUPPLIES = "SUPPLIES"                       # mine → plant
    TRANSPORTS_VIA = "TRANSPORTS_VIA"           # mine → hub → plant
    DEPENDS_ON = "DEPENDS_ON"                   # plant → grid_region
    CONNECTS_TO = "CONNECTS_TO"                 # grid_region → load_center
    LOCATED_IN = "LOCATED_IN"                   # any node → geographic_region
    POTENTIALLY_AFFECTS = "POTENTIALLY_AFFECTS"  # hazard → node
    ALTERNATIVE_TO = "ALTERNATIVE_TO"           # route → route


# ─────────────────────────────────────────────────────────────────
# Node Models
# ─────────────────────────────────────────────────────────────────


class GraphNode(BaseModel):
    """Base model for all infrastructure graph nodes.

    Every node has a stable UUID, a human-readable name, a type,
    optional geometry, capacity, risk metrics, and data quality.
    """

    model_config = ConfigDict(populate_by_name=True)

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        description="Stable UUID for this graph node",
    )
    name: str = Field(min_length=1, description="Human-readable node name")
    node_type: NodeType = Field(description="Infrastructure asset type")
    latitude: float | None = Field(
        default=None, ge=-90.0, le=90.0,
        description="WGS84 latitude (EPSG:4326)",
    )
    longitude: float | None = Field(
        default=None, ge=-180.0, le=180.0,
        description="WGS84 longitude (EPSG:4326)",
    )
    capacity: float | None = Field(
        default=None, ge=0.0,
        description="Capacity in type-specific units (MW for plants, MT/yr for mines)",
    )
    current_risk_probability: float | None = Field(
        default=None, ge=0.0, le=1.0,
        description="Latest risk probability from ML model",
    )
    risk_class: str | None = Field(
        default=None,
        description="Risk classification (LOW/MEDIUM/HIGH/CRITICAL)",
    )
    last_updated: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc),
        description="UTC timestamp of last data update",
    )
    is_active: bool = Field(
        default=True,
        description="Whether this asset is currently operational",
    )
    data_quality_score: float = Field(
        default=1.0, ge=0.0, le=1.0,
        description="Data quality score [0, 1]. 1.0 = fully verified.",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional type-specific attributes",
    )

    @field_validator("last_updated")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        """INV-004: All timestamps must be UTC-aware."""
        if v.tzinfo is None:
            raise ValueError(
                "last_updated must be UTC-aware. INV-004 violation."
            )
        return v


class PowerPlantNode(GraphNode):
    """A thermal/hydro/renewable power generation plant node."""

    node_type: NodeType = Field(default=NodeType.POWER_PLANT, frozen=True)
    installed_capacity_mw: float = Field(
        gt=0.0, description="Installed generation capacity in MW",
    )
    plant_type: str = Field(
        default="thermal_coal",
        description="Generation technology type",
    )
    owner: str | None = Field(default=None, description="Operating entity")
    state: str = Field(description="Indian state where the plant is located")
    normative_stock_days: float = Field(
        default=30.0, gt=0.0,
        description="CEA normative coal stock requirement in days",
    )
    critical_stock_threshold_days: float = Field(
        default=7.0, gt=0.0,
        description="Days of stock below which plant is CRITICAL",
    )
    current_stock_days: float | None = Field(
        default=None, ge=0.0,
        description="Current coal stock in days (from latest observation)",
    )
    daily_consumption_tonnes: float | None = Field(
        default=None, gt=0.0,
        description="Average daily coal consumption in tonnes",
    )


class CoalMineNode(GraphNode):
    """A coal production mine node."""

    node_type: NodeType = Field(default=NodeType.COAL_MINE, frozen=True)
    annual_capacity_mt: float | None = Field(
        default=None, gt=0.0,
        description="Annual production capacity in million tonnes",
    )
    mine_type: str | None = Field(
        default=None,
        description="e.g., 'opencast', 'underground', 'mixed'",
    )
    operator: str | None = Field(
        default=None,
        description="e.g., 'CIL', 'SCCL', 'captive'",
    )
    daily_output_tonnes: float | None = Field(
        default=None, gt=0.0,
        description="Average daily production output in tonnes",
    )


class TransportHubNode(GraphNode):
    """A transport interchange point (rail junction, port, etc.)."""

    node_type: NodeType = Field(default=NodeType.TRANSPORT_HUB, frozen=True)
    hub_type: str = Field(
        default="rail_junction",
        description="Type of hub: 'rail_junction', 'port', 'road_junction'",
    )
    daily_throughput_tonnes: float | None = Field(
        default=None, gt=0.0,
        description="Maximum daily throughput in tonnes",
    )


class GridRegionNode(GraphNode):
    """An electrical grid region (e.g., state/regional grid)."""

    node_type: NodeType = Field(default=NodeType.GRID_REGION, frozen=True)
    region_code: str = Field(description="Grid region code (e.g., 'NR', 'ER', 'SR')")
    peak_demand_mw: float | None = Field(
        default=None, gt=0.0,
        description="Peak demand in MW for this region",
    )
    installed_capacity_mw: float | None = Field(
        default=None, gt=0.0,
        description="Total installed generation capacity in the region",
    )


class LoadCenterNode(GraphNode):
    """A major load center (city/industrial zone) consuming power."""

    node_type: NodeType = Field(default=NodeType.LOAD_CENTER, frozen=True)
    peak_demand_mw: float | None = Field(
        default=None, gt=0.0,
        description="Peak demand in MW",
    )
    population_millions: float | None = Field(
        default=None, gt=0.0,
        description="Approximate population served (millions)",
    )


class WeatherHazardNode(GraphNode):
    """A weather hazard event that may affect infrastructure."""

    node_type: NodeType = Field(default=NodeType.WEATHER_HAZARD, frozen=True)
    hazard_type: str = Field(
        description="e.g., 'cyclone', 'flood', 'heatwave'",
    )
    severity: float = Field(
        ge=0.0, le=1.0,
        description="Normalized severity [0, 1]",
    )
    radius_km: float | None = Field(
        default=None, gt=0.0,
        description="Radius of impact in km",
    )
    start_time: datetime | None = Field(default=None)
    end_time: datetime | None = Field(default=None)


# ─────────────────────────────────────────────────────────────────
# Edge Models
# ─────────────────────────────────────────────────────────────────


class GraphEdge(BaseModel):
    """Base model for all infrastructure graph edges.

    Represents a typed relationship between two graph nodes.
    All edges have source/target UUIDs, a relationship type,
    and optional capacity, distance, and reliability metadata.
    """

    model_config = ConfigDict(populate_by_name=True)

    source_id: uuid.UUID = Field(description="Source node UUID")
    target_id: uuid.UUID = Field(description="Target node UUID")
    relationship: RelationshipType = Field(description="Relationship type")
    capacity: float | None = Field(
        default=None, ge=0.0,
        description="Edge capacity in type-specific units",
    )
    distance_km: float | None = Field(
        default=None, gt=0.0,
        description="Distance in km (for transport edges)",
    )
    reliability_score: float = Field(
        default=1.0, ge=0.0, le=1.0,
        description="Reliability score [0, 1]. 1.0 = fully reliable.",
    )
    confidence: float = Field(
        default=1.0, ge=0.0, le=1.0,
        description="Confidence in this relationship's existence [0, 1]",
    )
    source: str = Field(
        default="fixture",
        description="Data source for this edge",
    )
    effective_from: datetime | None = Field(
        default=None,
        description="UTC timestamp from which this edge is effective",
    )
    effective_to: datetime | None = Field(
        default=None,
        description="UTC timestamp until which this edge is effective (None = current)",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional relationship-specific attributes",
    )

    @field_validator("effective_from", "effective_to")
    @classmethod
    def timestamps_must_be_utc(cls, v: datetime | None) -> datetime | None:
        """INV-004: All timestamps must be UTC-aware."""
        if v is not None and v.tzinfo is None:
            raise ValueError(
                "Edge timestamps must be UTC-aware. INV-004 violation."
            )
        return v


class SuppliesEdge(GraphEdge):
    """Mine → Plant supply relationship."""

    relationship: RelationshipType = Field(
        default=RelationshipType.SUPPLIES, frozen=True,
    )
    capacity_tonnes_per_day: float | None = Field(
        default=None, gt=0.0,
        description="Daily supply capacity in tonnes",
    )


class TransportsViaEdge(GraphEdge):
    """Transport route connecting supply chain nodes."""

    relationship: RelationshipType = Field(
        default=RelationshipType.TRANSPORTS_VIA, frozen=True,
    )
    route_type: str = Field(
        default="rail",
        description="Transport mode: 'rail', 'road', 'waterway'",
    )


class DependsOnEdge(GraphEdge):
    """Asset depends on another asset (e.g., plant → grid)."""

    relationship: RelationshipType = Field(
        default=RelationshipType.DEPENDS_ON, frozen=True,
    )


class ConnectsToEdge(GraphEdge):
    """Grid region connects to a load center."""

    relationship: RelationshipType = Field(
        default=RelationshipType.CONNECTS_TO, frozen=True,
    )
    capacity_mw: float | None = Field(
        default=None, gt=0.0,
        description="Transmission capacity in MW",
    )


class LocatedInEdge(GraphEdge):
    """Asset is located in a geographic region."""

    relationship: RelationshipType = Field(
        default=RelationshipType.LOCATED_IN, frozen=True,
    )


class PotentiallyAffectsEdge(GraphEdge):
    """Weather hazard potentially affects an asset."""

    relationship: RelationshipType = Field(
        default=RelationshipType.POTENTIALLY_AFFECTS, frozen=True,
    )
    probability: float = Field(
        ge=0.0, le=1.0,
        description="Probability that the hazard affects this asset",
    )
    radius_km: float | None = Field(
        default=None, gt=0.0,
        description="Radius within which the hazard is relevant",
    )


class AlternativeToEdge(GraphEdge):
    """One route is an alternative to another."""

    relationship: RelationshipType = Field(
        default=RelationshipType.ALTERNATIVE_TO, frozen=True,
    )
    capacity_factor: float = Field(
        default=1.0, ge=0.0, le=1.0,
        description="Fraction of original route capacity this alternative provides",
    )
