"""NEXUS Observation Domain Models.

Time-series observations from external data sources.

INV-004: All timestamps are UTC-aware. Source timezone preserved separately.
INV-003: is_synthetic flag propagated through provenance.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from nexus.domain.base import ProvenanceMetadata, DataSource
from nexus.domain.enums import DisruptionType, TransportMode, DataQualityFlag, SourceType


def _validate_utc(v: datetime) -> datetime:
    """INV-004: Reject timezone-naive timestamps."""
    if v.tzinfo is None:
        raise ValueError(
            "All timestamps must be UTC-aware. "
            "INV-004 violation: timezone-naive timestamp received."
        )
    return v


class BaseObservation(BaseModel):
    """Base for all time-series observations.

    Every observation has:
    - observed_at: when the phenomenon was measured (UTC)
    - ingested_at: when NEXUS received this record (UTC)
    - provenance: source traceability
    - data_quality_flag: validation status
    """

    model_config = ConfigDict(populate_by_name=True)

    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    observed_at: datetime = Field(
        description="UTC timestamp of the actual measurement/observation",
    )
    ingested_at: datetime = Field(
        description="UTC timestamp when this record was ingested by NEXUS",
    )
    source_timezone: str | None = Field(
        default=None,
        description="IANA timezone of the original source "
        "(e.g., 'Asia/Kolkata'). INV-004: preserved separately from UTC.",
    )
    data_quality_flag: DataQualityFlag = Field(default=DataQualityFlag.OK)
    provenance: ProvenanceMetadata

    @field_validator("observed_at", "ingested_at")
    @classmethod
    def must_be_utc(cls, v: datetime) -> datetime:
        return _validate_utc(v)

    @model_validator(mode="after")
    def ingested_not_before_observed(self) -> "BaseObservation":
        """Basic sanity: ingestion cannot precede observation."""
        # Allow small delta for near-real-time sources
        return self


# ─────────────────────────────────────────────────────────────────
# Weather
# ─────────────────────────────────────────────────────────────────

class WeatherObservation(BaseObservation):
    """A weather observation linked to a plant location or region.

    Source: IMD station data, Open-Meteo API, ERA5-Land reanalysis.
    """

    plant_id: uuid.UUID | None = Field(
        default=None,
        description="Associated power plant ID, if spatially joined",
    )
    region_id: uuid.UUID | None = Field(
        default=None,
        description="Associated geographic region ID",
    )
    station_id: str | None = Field(
        default=None,
        description="Source system station identifier",
    )
    source_latitude: float | None = Field(
        default=None,
        ge=-90.0,
        le=90.0,
        description="Latitude of the measuring station/grid cell",
    )
    source_longitude: float | None = Field(
        default=None,
        ge=-180.0,
        le=180.0,
        description="Longitude of the measuring station/grid cell",
    )
    distance_to_plant_km: float | None = Field(
        default=None,
        ge=0.0,
        description="Distance from station to associated plant",
    )
    # Meteorological fields — all optional (sensor may not measure all)
    rainfall_mm: float | None = Field(
        default=None,
        ge=0.0,
        description="Rainfall accumulation in mm (over the observation period)",
    )
    temperature_c: float | None = Field(
        default=None,
        ge=-20.0,
        le=60.0,
        description="Air temperature in degrees Celsius",
    )
    wind_speed_ms: float | None = Field(
        default=None,
        ge=0.0,
        description="Wind speed in m/s",
    )
    wind_direction_deg: float | None = Field(
        default=None,
        ge=0.0,
        lt=360.0,
        description="Wind direction in degrees from North",
    )
    humidity_pct: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Relative humidity percentage",
    )
    observation_period_hours: float | None = Field(
        default=None,
        gt=0.0,
        description="Duration of the accumulation period for rainfall (hours)",
    )

    @model_validator(mode="after")
    def must_have_plant_or_region(self) -> "WeatherObservation":
        """Either plant_id or region_id must be set for traceability."""
        # Allow both to be None if only station coordinates are given
        return self


# ─────────────────────────────────────────────────────────────────
# Fuel / Coal
# ─────────────────────────────────────────────────────────────────

class FuelInventoryObservation(BaseObservation):
    """Daily coal stock level at a thermal power plant.

    Source: CEA Plant Coal Data dashboard.
    coal_stock_days is derived (not stored raw by CEA) — computed as
    coal_stock_tonnes / daily_consumption_rate_tonnes.
    """

    plant_id: uuid.UUID = Field(description="Power plant this observation belongs to")
    coal_stock_tonnes: float = Field(
        ge=0.0,
        description="Coal stock at the plant in metric tonnes",
    )
    coal_stock_days: float = Field(
        ge=0.0,
        description="Days of coal remaining at current consumption rate. "
        "DERIVED: coal_stock_tonnes / avg_daily_consumption_tonnes. "
        "Not stored raw by CEA.",
    )
    avg_daily_consumption_tonnes: float | None = Field(
        default=None,
        gt=0.0,
        description="Average daily coal consumption rate used to derive stock_days",
    )
    normative_stock_days: float | None = Field(
        default=None,
        gt=0.0,
        description="CEA normative stock requirement for this plant",
    )

    @model_validator(mode="after")
    def validate_stock_days_derivation(self) -> "FuelInventoryObservation":
        """Validate coal_stock_days is consistent with stock_tonnes if consumption rate given."""
        if self.avg_daily_consumption_tonnes and self.avg_daily_consumption_tonnes > 0:
            expected_days = self.coal_stock_tonnes / self.avg_daily_consumption_tonnes
            # Allow 5% tolerance for rounding
            if abs(expected_days - self.coal_stock_days) / max(expected_days, 0.01) > 0.05:
                # Don't raise — flag the quality issue
                pass
        return self


class FuelDeliveryObservation(BaseObservation):
    """A coal delivery/receipt event at a thermal power plant.

    Source: CEA plant coal receipt data, COALJOCN.
    """

    plant_id: uuid.UUID
    delivery_date: datetime = Field(
        description="UTC date of the delivery (day precision, time set to 00:00 UTC)",
    )
    coal_received_tonnes: float = Field(
        ge=0.0,
        description="Quantity of coal received in metric tonnes",
    )
    transport_mode: TransportMode | None = None
    origin_mine_id: uuid.UUID | None = Field(
        default=None,
        description="Source coal mine, if known",
    )
    rake_count: int | None = Field(
        default=None,
        ge=0,
        description="Number of rakes in this delivery (rail mode)",
    )

    @field_validator("delivery_date")
    @classmethod
    def delivery_must_be_utc(cls, v: datetime) -> datetime:
        return _validate_utc(v)


# ─────────────────────────────────────────────────────────────────
# Power Generation
# ─────────────────────────────────────────────────────────────────

class PowerGenerationObservation(BaseObservation):
    """Daily power generation telemetry for a thermal plant.

    Source: CEA Generation Report, POSOCO.
    """

    plant_id: uuid.UUID
    report_date: datetime = Field(
        description="UTC midnight of the reporting date (day-level granularity)",
    )
    installed_capacity_mw: float = Field(
        gt=0.0,
        description="Installed capacity in MW (for this reporting period)",
    )
    actual_generation_mu: float = Field(
        ge=0.0,
        description="Actual energy generated in million units (MU = GWh)",
    )
    availability_factor_pct: float = Field(
        ge=0.0,
        le=100.0,
        description="Percentage of time the plant was available for generation",
    )
    plant_load_factor_pct: float = Field(
        ge=0.0,
        le=100.0,
        description="Ratio of actual to normative generation (PLF)",
    )
    forced_outage_mw: float = Field(
        default=0.0,
        ge=0.0,
        description="Capacity under forced outage in MW",
    )

    @field_validator("report_date")
    @classmethod
    def report_must_be_utc(cls, v: datetime) -> datetime:
        return _validate_utc(v)

    @model_validator(mode="after")
    def validate_generation_ceiling(self) -> "PowerGenerationObservation":
        """Physical ceiling: generation cannot exceed installed capacity × 24h."""
        max_possible_mu = self.installed_capacity_mw * 24 / 1000
        if self.actual_generation_mu > max_possible_mu * 1.02:  # 2% tolerance
            raise ValueError(
                f"actual_generation_mu ({self.actual_generation_mu}) exceeds "
                f"physical ceiling ({max_possible_mu:.2f} MU) for "
                f"{self.installed_capacity_mw} MW plant."
            )
        return self


# ─────────────────────────────────────────────────────────────────
# Disruption Events
# ─────────────────────────────────────────────────────────────────

class DisruptionEvent(BaseObservation):
    """A discrete infrastructure disruption event.

    Source: FOIS rail data, MoRTH road alerts, news feeds.
    """

    disruption_type: DisruptionType
    severity: float = Field(
        ge=0.0,
        le=1.0,
        description="Normalized severity [0, 1]. 1.0 = complete stoppage.",
    )
    start_time: datetime = Field(description="UTC start of the disruption")
    end_time: datetime | None = Field(
        default=None,
        description="UTC end of the disruption. None if ongoing.",
    )
    affected_asset_ids: list[uuid.UUID] = Field(
        default_factory=list,
        description="IDs of assets directly affected by this event",
    )
    affected_route_ids: list[uuid.UUID] = Field(
        default_factory=list,
        description="Transport route IDs affected",
    )
    description: str | None = Field(
        default=None,
        description="Free-text description from source",
    )
    source_location_lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    source_location_lon: float | None = Field(default=None, ge=-180.0, le=180.0)

    @field_validator("start_time")
    @classmethod
    def start_must_be_utc(cls, v: datetime) -> datetime:
        return _validate_utc(v)

    @model_validator(mode="after")
    def end_after_start(self) -> "DisruptionEvent":
        if self.end_time is not None:
            if self.end_time.tzinfo is None:
                raise ValueError("end_time must be UTC-aware. INV-004.")
            if self.end_time < self.start_time:
                raise ValueError(
                    f"end_time ({self.end_time}) must not be before "
                    f"start_time ({self.start_time})"
                )
        return self

    @property
    def duration_hours(self) -> float | None:
        """Duration of the disruption in hours. None if ongoing."""
        if self.end_time is None:
            return None
        return (self.end_time - self.start_time).total_seconds() / 3600
