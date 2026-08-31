"""NEXUS Physical Infrastructure Asset Models.

Concrete asset types that extend the base Asset class.
All models are Pydantic v2 with strict field validation.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from pydantic import Field, field_validator, model_validator

from nexus.domain.base import Asset, ProvenanceMetadata, GeoPoint
from nexus.domain.enums import AssetType, PlantType, TransportMode


# ─────────────────────────────────────────────────────────────────
# Power Plant
# ─────────────────────────────────────────────────────────────────

class PowerPlant(Asset):
    """A thermal/hydro/renewable power generation plant.

    Focus for Phase 1: thermal coal plants in India.
    CEA plant code stored in source_id.
    """

    asset_type: AssetType = Field(default=AssetType.POWER_PLANT, frozen=True)
    installed_capacity_mw: float = Field(
        gt=0.0,
        description="Installed/name-plate generation capacity in MW",
    )
    plant_type: PlantType = Field(description="Generation technology type")
    owner: str | None = Field(
        default=None,
        description="Operating entity (e.g., NTPC, CESC, MAHAGENCO)",
    )
    state: str = Field(
        min_length=2,
        description="Indian state where the plant is located",
    )
    district: str | None = Field(default=None)
    operational_since: date | None = Field(
        default=None,
        description="Date when the plant was commissioned",
    )
    normative_stock_days: float = Field(
        default=30.0,
        gt=0.0,
        description="CEA normative coal stock requirement in days. Default 30 days.",
    )
    critical_stock_threshold_days: float = Field(
        default=7.0,
        gt=0.0,
        description="Days of stock below which the plant is classified as CRITICAL. "
        "MODELING ASSUMPTION — not verified against CEA operational threshold.",
    )

    @field_validator("state")
    @classmethod
    def validate_indian_state(cls, v: str) -> str:
        """Validate that state is a recognized Indian state/UT name."""
        valid_states = {
            "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar",
            "Chhattisgarh", "Goa", "Gujarat", "Haryana", "Himachal Pradesh",
            "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra",
            "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
            "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
            "Uttar Pradesh", "Uttarakhand", "West Bengal",
            # Union Territories
            "Andaman and Nicobar Islands", "Chandigarh",
            "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
            "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
        }
        if v not in valid_states:
            raise ValueError(
                f"'{v}' is not a recognized Indian state/UT. "
                f"Valid values: {sorted(valid_states)}"
            )
        return v


# ─────────────────────────────────────────────────────────────────
# Coal Mine
# ─────────────────────────────────────────────────────────────────

class CoalMine(Asset):
    """A coal production mine that supplies thermal power plants."""

    asset_type: AssetType = Field(default=AssetType.COAL_MINE, frozen=True)
    annual_capacity_mt: float | None = Field(
        default=None,
        gt=0.0,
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
    state: str | None = None
    district: str | None = None


# ─────────────────────────────────────────────────────────────────
# Transport Assets
# ─────────────────────────────────────────────────────────────────

class TransportRoute(Asset):
    """A named freight transport route connecting supply and demand nodes.

    A route may consist of multiple segments (rail + road).
    """

    asset_type: AssetType = Field(default=AssetType.TRANSPORT_ROUTE, frozen=True)
    origin_id: uuid.UUID = Field(description="ID of the origin asset (mine or port)")
    destination_id: uuid.UUID = Field(description="ID of the destination asset (plant)")
    primary_mode: TransportMode
    distance_km: float | None = Field(default=None, gt=0.0)
    typical_transit_days: float | None = Field(
        default=None,
        gt=0.0,
        description="Typical transit time under normal conditions",
    )


class RailSegment(Asset):
    """A stretch of railway track used for coal freight movement.

    FOIS segment codes stored in source_id.
    """

    asset_type: AssetType = Field(default=AssetType.RAIL_SEGMENT, frozen=True)
    from_station: str = Field(description="Origin railway station code")
    to_station: str = Field(description="Destination railway station code")
    length_km: float | None = Field(default=None, gt=0.0)
    zone: str | None = Field(
        default=None,
        description="Indian Railways zone (e.g., 'ECR', 'SER', 'WCR')",
    )
    freight_capacity_rakes_per_day: int | None = Field(
        default=None,
        gt=0,
        description="Maximum coal rakes per day under normal conditions",
    )
    start_point: GeoPoint | None = None
    end_point: GeoPoint | None = None


class RoadSegment(Asset):
    """A stretch of national/state highway relevant to coal transport."""

    asset_type: AssetType = Field(default=AssetType.ROAD_SEGMENT, frozen=True)
    highway_number: str | None = Field(
        default=None,
        description="e.g., 'NH-19', 'SH-5'",
    )
    from_location: str | None = None
    to_location: str | None = None
    length_km: float | None = Field(default=None, gt=0.0)
    surface_type: str | None = Field(
        default=None,
        description="e.g., 'paved', 'gravel'",
    )
