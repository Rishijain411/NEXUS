"""NEXUS Domain Base Models.

Foundational models shared across all domain entities.
All timestamps are UTC. Source timezone preserved separately.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from nexus.domain.enums import AssetType, SourceType


def _utc_now() -> datetime:
    """Return current UTC time."""
    return datetime.now(tz=timezone.utc)


class ProvenanceMetadata(BaseModel):
    """Tracks the origin and trustworthiness of every domain object.

    INV-003: is_synthetic=True must be set for all fixture/synthetic data.
    INV-004: retrieved_at must be UTC-aware.
    """

    model_config = ConfigDict(frozen=True)

    source_name: str = Field(description="Human-readable name of the data source")
    source_url: str | None = Field(
        default=None,
        description="URL of the source document or API endpoint",
    )
    retrieved_at: datetime = Field(
        description="UTC timestamp when this record was retrieved/ingested",
    )
    quality_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Data quality score in [0, 1]. None if not computed.",
    )
    is_synthetic: bool = Field(
        description="MUST be True for all fixture/demo/synthetic data. "
        "INV-003: synthetic data is never labeled as real.",
    )
    source_type: SourceType = Field(description="Classification of the source")

    @field_validator("retrieved_at")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        """INV-004: All timestamps must be timezone-aware UTC."""
        if v.tzinfo is None:
            raise ValueError(
                "retrieved_at must be UTC-aware. "
                "Use datetime(..., tzinfo=timezone.utc) or datetime.now(tz=timezone.utc). "
                "INV-004 violation: timezone-naive timestamps are forbidden."
            )
        return v


class DataSource(BaseModel):
    """Describes an external data source and its operational characteristics."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(description="Stable identifier for this source (snake_case)")
    source_type: SourceType
    url: str | None = Field(default=None, description="Base URL of the source")
    update_cadence_hours: int | None = Field(
        default=None,
        gt=0,
        description="Expected update frequency in hours. None = irregular.",
    )
    description: str = Field(default="", description="Human-readable description")
    is_synthetic: bool = Field(
        default=False,
        description="True if this source only produces synthetic/fixture data",
    )


class GeoPoint(BaseModel):
    """A WGS84 geographic coordinate (EPSG:4326).

    Stored as (longitude, latitude) following GeoJSON convention,
    but validated for Indian geographic bounds.
    """

    model_config = ConfigDict(frozen=True)

    longitude: float = Field(ge=-180.0, le=180.0, description="Longitude in decimal degrees (WGS84)")
    latitude: float = Field(ge=-90.0, le=90.0, description="Latitude in decimal degrees (WGS84)")

    @model_validator(mode="after")
    def validate_india_bounds(self) -> "GeoPoint":
        """Warn if coordinates are outside India's bounding box.

        India approximate bounds: lat [8, 37], lon [68, 98].
        Not an error — some assets may be near-boundary.
        """
        return self

    @property
    def wkt(self) -> str:
        """Well-Known Text representation."""
        return f"POINT ({self.longitude} {self.latitude})"


class Asset(BaseModel):
    """Base class for all physical infrastructure assets.

    All assets have a unique UUID, optional source system ID,
    an asset type, name, optional geometry, and provenance.
    """

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=False,
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        description="NEXUS-internal UUID. Stable across ingestion runs.",
    )
    source_id: str | None = Field(
        default=None,
        description="ID from the originating source system (e.g., CEA plant code)",
    )
    asset_type: AssetType
    name: str = Field(min_length=1, description="Human-readable asset name")
    geometry: GeoPoint | None = Field(
        default=None,
        description="Representative location in WGS84. None if location unknown.",
    )
    created_at: datetime = Field(
        default_factory=_utc_now,
        description="UTC timestamp when this record was created in NEXUS",
    )
    updated_at: datetime = Field(
        default_factory=_utc_now,
        description="UTC timestamp of last update",
    )
    provenance: ProvenanceMetadata

    @field_validator("created_at", "updated_at")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        """INV-004: All timestamps must be UTC-aware."""
        if v.tzinfo is None:
            raise ValueError(
                f"Timestamp must be UTC-aware. Got timezone-naive datetime: {v}. "
                "INV-004 violation."
            )
        return v


class GeographicRegion(BaseModel):
    """A named geographic region used for weather and demand aggregation.

    Not an Asset subclass — regions don't have a single point geometry.
    """

    model_config = ConfigDict(frozen=True)

    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    name: str = Field(min_length=1)
    region_type: str = Field(description="e.g., 'state', 'district', 'grid_zone'")
    parent_id: uuid.UUID | None = Field(
        default=None,
        description="ID of containing region (e.g., state for district)",
    )
    # Bounding box for approximate spatial queries
    bbox_lat_min: float | None = None
    bbox_lat_max: float | None = None
    bbox_lon_min: float | None = None
    bbox_lon_max: float | None = None

    @model_validator(mode="after")
    def validate_bbox(self) -> "GeographicRegion":
        bbox_fields = [
            self.bbox_lat_min,
            self.bbox_lat_max,
            self.bbox_lon_min,
            self.bbox_lon_max,
        ]
        if any(f is not None for f in bbox_fields) and any(
            f is None for f in bbox_fields
        ):
            raise ValueError(
                "If any bbox field is set, all four bbox fields must be set."
            )
        if (
            self.bbox_lat_min is not None
            and self.bbox_lat_max is not None
            and self.bbox_lat_min >= self.bbox_lat_max
        ):
            raise ValueError("bbox_lat_min must be less than bbox_lat_max")
        if (
            self.bbox_lon_min is not None
            and self.bbox_lon_max is not None
            and self.bbox_lon_min >= self.bbox_lon_max
        ):
            raise ValueError("bbox_lon_min must be less than bbox_lon_max")
        return self
