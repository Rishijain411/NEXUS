"""Test suite for NEXUS domain models.

Covers: all domain entities, invariant enforcement (INV-003, INV-004),
validation rules, and serialization.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

import pytest

from nexus.domain.enums import (
    AssetType, PlantType, RiskClass, SourceType, DisruptionType, TransportMode,
)
from nexus.domain.base import ProvenanceMetadata, DataSource, GeoPoint, GeographicRegion
from nexus.domain.assets import PowerPlant, CoalMine, RailSegment, RoadSegment, TransportRoute
from nexus.domain.observations import (
    WeatherObservation, FuelInventoryObservation, FuelDeliveryObservation,
    PowerGenerationObservation, DisruptionEvent,
)
from nexus.domain.predictions import FactorContribution, Prediction


# ─────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────

UTC = timezone.utc

@pytest.fixture()
def synthetic_provenance() -> ProvenanceMetadata:
    return ProvenanceMetadata(
        source_name="test_fixture",
        retrieved_at=datetime(2024, 1, 1, tzinfo=UTC),
        is_synthetic=True,
        source_type=SourceType.FIXTURE,
    )


@pytest.fixture()
def plant_id() -> uuid.UUID:
    return uuid.UUID("00000000-0000-0000-0000-000000000001")


@pytest.fixture()
def power_plant(synthetic_provenance: ProvenanceMetadata) -> PowerPlant:
    return PowerPlant(
        name="NTPC Vindhyachal",
        source_id="NTPC_VINDHYACHAL",
        installed_capacity_mw=4760.0,
        plant_type=PlantType.THERMAL_COAL,
        owner="NTPC",
        state="Madhya Pradesh",
        district="Singrauli",
        geometry=GeoPoint(longitude=82.67, latitude=24.11),
        provenance=synthetic_provenance,
    )


# ─────────────────────────────────────────────────────────────────
# ProvenanceMetadata Tests
# ─────────────────────────────────────────────────────────────────

class TestProvenanceMetadata:
    def test_valid_provenance(self) -> None:
        prov = ProvenanceMetadata(
            source_name="cea",
            retrieved_at=datetime(2024, 1, 1, tzinfo=UTC),
            is_synthetic=True,
            source_type=SourceType.FIXTURE,
        )
        assert prov.source_name == "cea"
        assert prov.is_synthetic is True

    def test_inv004_rejects_naive_datetime(self) -> None:
        """INV-004: Timezone-naive timestamps must be rejected."""
        with pytest.raises(ValueError, match="UTC-aware"):
            ProvenanceMetadata(
                source_name="test",
                retrieved_at=datetime(2024, 1, 1),  # naive — should fail
                is_synthetic=True,
                source_type=SourceType.FIXTURE,
            )

    def test_quality_score_bounds(self) -> None:
        with pytest.raises(ValueError):
            ProvenanceMetadata(
                source_name="test",
                retrieved_at=datetime(2024, 1, 1, tzinfo=UTC),
                is_synthetic=True,
                source_type=SourceType.FIXTURE,
                quality_score=1.5,  # > 1.0, invalid
            )


# ─────────────────────────────────────────────────────────────────
# PowerPlant Tests
# ─────────────────────────────────────────────────────────────────

class TestPowerPlant:
    def test_valid_plant(self, power_plant: PowerPlant) -> None:
        assert power_plant.name == "NTPC Vindhyachal"
        assert power_plant.state == "Madhya Pradesh"
        assert power_plant.asset_type == AssetType.POWER_PLANT
        assert power_plant.installed_capacity_mw == 4760.0

    def test_invalid_state(self, synthetic_provenance: ProvenanceMetadata) -> None:
        with pytest.raises(ValueError, match="not a recognized Indian state"):
            PowerPlant(
                name="Test Plant",
                installed_capacity_mw=100.0,
                plant_type=PlantType.THERMAL_COAL,
                state="Fakestan",  # Invalid
                provenance=synthetic_provenance,
            )

    def test_negative_capacity_rejected(self, synthetic_provenance: ProvenanceMetadata) -> None:
        with pytest.raises(ValueError):
            PowerPlant(
                name="Test",
                installed_capacity_mw=-100.0,
                plant_type=PlantType.THERMAL_COAL,
                state="Gujarat",
                provenance=synthetic_provenance,
            )

    def test_inv003_is_synthetic_in_provenance(self, power_plant: PowerPlant) -> None:
        """INV-003: Every fixture plant must have is_synthetic=True."""
        assert power_plant.provenance.is_synthetic is True

    def test_serialization(self, power_plant: PowerPlant) -> None:
        """Domain models must be JSON-serializable."""
        data = power_plant.model_dump()
        assert data["name"] == "NTPC Vindhyachal"
        assert "provenance" in data
        assert data["provenance"]["is_synthetic"] is True

    def test_auto_uuid(self, power_plant: PowerPlant) -> None:
        assert isinstance(power_plant.id, uuid.UUID)


# ─────────────────────────────────────────────────────────────────
# GeoPoint Tests
# ─────────────────────────────────────────────────────────────────

class TestGeoPoint:
    def test_valid_india_coordinate(self) -> None:
        pt = GeoPoint(longitude=82.67, latitude=24.11)
        assert pt.wkt == "POINT (82.67 24.11)"

    def test_invalid_longitude(self) -> None:
        with pytest.raises(ValueError):
            GeoPoint(longitude=200.0, latitude=24.0)

    def test_invalid_latitude(self) -> None:
        with pytest.raises(ValueError):
            GeoPoint(longitude=82.0, latitude=100.0)


# ─────────────────────────────────────────────────────────────────
# WeatherObservation Tests
# ─────────────────────────────────────────────────────────────────

class TestWeatherObservation:
    def test_valid_observation(self, synthetic_provenance: ProvenanceMetadata, plant_id: uuid.UUID) -> None:
        obs = WeatherObservation(
            plant_id=plant_id,
            observed_at=datetime(2024, 7, 1, 8, 0, tzinfo=UTC),
            ingested_at=datetime(2024, 7, 1, 9, 0, tzinfo=UTC),
            source_timezone="Asia/Kolkata",
            rainfall_mm=45.0,
            temperature_c=28.0,
            provenance=synthetic_provenance,
        )
        assert obs.rainfall_mm == 45.0
        assert obs.source_timezone == "Asia/Kolkata"

    def test_inv004_naive_observed_at_rejected(self, synthetic_provenance: ProvenanceMetadata) -> None:
        """INV-004: Naive timestamps in observations must be rejected."""
        with pytest.raises(ValueError, match="UTC-aware"):
            WeatherObservation(
                observed_at=datetime(2024, 7, 1, 8, 0),  # naive
                ingested_at=datetime(2024, 7, 1, 9, 0, tzinfo=UTC),
                provenance=synthetic_provenance,
            )

    def test_rainfall_must_be_non_negative(self, synthetic_provenance: ProvenanceMetadata) -> None:
        with pytest.raises(ValueError):
            WeatherObservation(
                observed_at=datetime(2024, 7, 1, tzinfo=UTC),
                ingested_at=datetime(2024, 7, 1, tzinfo=UTC),
                rainfall_mm=-5.0,  # Invalid
                provenance=synthetic_provenance,
            )


# ─────────────────────────────────────────────────────────────────
# FuelInventoryObservation Tests
# ─────────────────────────────────────────────────────────────────

class TestFuelInventoryObservation:
    def test_valid_fuel_obs(self, synthetic_provenance: ProvenanceMetadata, plant_id: uuid.UUID) -> None:
        obs = FuelInventoryObservation(
            plant_id=plant_id,
            observed_at=datetime(2024, 7, 1, tzinfo=UTC),
            ingested_at=datetime(2024, 7, 1, tzinfo=UTC),
            coal_stock_tonnes=200000.0,
            coal_stock_days=21.0,
            provenance=synthetic_provenance,
        )
        assert obs.coal_stock_days == 21.0

    def test_negative_stock_rejected(self, synthetic_provenance: ProvenanceMetadata, plant_id: uuid.UUID) -> None:
        with pytest.raises(ValueError):
            FuelInventoryObservation(
                plant_id=plant_id,
                observed_at=datetime(2024, 7, 1, tzinfo=UTC),
                ingested_at=datetime(2024, 7, 1, tzinfo=UTC),
                coal_stock_tonnes=-100.0,  # Invalid
                coal_stock_days=0.0,
                provenance=synthetic_provenance,
            )


# ─────────────────────────────────────────────────────────────────
# PowerGenerationObservation Tests
# ─────────────────────────────────────────────────────────────────

class TestPowerGenerationObservation:
    def test_physical_ceiling_enforced(self, synthetic_provenance: ProvenanceMetadata, plant_id: uuid.UUID) -> None:
        """Actual generation must not exceed installed capacity × 24h."""
        with pytest.raises(ValueError, match="physical ceiling"):
            PowerGenerationObservation(
                plant_id=plant_id,
                observed_at=datetime(2024, 7, 1, tzinfo=UTC),
                ingested_at=datetime(2024, 7, 1, tzinfo=UTC),
                report_date=datetime(2024, 7, 1, tzinfo=UTC),
                installed_capacity_mw=100.0,
                actual_generation_mu=999.0,  # 999 GWh from 100 MW is impossible
                availability_factor_pct=85.0,
                plant_load_factor_pct=80.0,
                provenance=synthetic_provenance,
            )


# ─────────────────────────────────────────────────────────────────
# DisruptionEvent Tests
# ─────────────────────────────────────────────────────────────────

class TestDisruptionEvent:
    def test_end_before_start_rejected(self, synthetic_provenance: ProvenanceMetadata) -> None:
        start = datetime(2024, 7, 10, tzinfo=UTC)
        end = datetime(2024, 7, 8, tzinfo=UTC)  # Before start — invalid
        with pytest.raises(ValueError, match="end_time.*must not be before"):
            DisruptionEvent(
                disruption_type=DisruptionType.FLOOD,
                severity=0.7,
                start_time=start,
                end_time=end,
                observed_at=start,
                ingested_at=start,
                provenance=synthetic_provenance,
            )

    def test_duration_hours_property(self, synthetic_provenance: ProvenanceMetadata) -> None:
        start = datetime(2024, 7, 10, 0, 0, tzinfo=UTC)
        end = datetime(2024, 7, 11, 12, 0, tzinfo=UTC)
        event = DisruptionEvent(
            disruption_type=DisruptionType.FLOOD,
            severity=0.8,
            start_time=start,
            end_time=end,
            observed_at=start,
            ingested_at=start,
            provenance=synthetic_provenance,
        )
        assert event.duration_hours == 36.0


# ─────────────────────────────────────────────────────────────────
# Prediction Tests
# ─────────────────────────────────────────────────────────────────

class TestPrediction:
    def test_risk_class_consistency(self) -> None:
        """risk_class must match risk_probability classification."""
        pred = Prediction.from_probability(
            plant_id=uuid.uuid4(),
            prediction_timestamp=datetime(2024, 7, 1, tzinfo=UTC),
            risk_probability=0.85,
            model_version="test-v1",
            feature_version="feat-v1",
            data_quality_score=0.9,
        )
        assert pred.risk_class == RiskClass.CRITICAL

    def test_inconsistent_risk_class_rejected(self) -> None:
        """Prediction with mismatched risk_class must be rejected."""
        with pytest.raises(ValueError, match="inconsistent"):
            Prediction(
                plant_id=uuid.uuid4(),
                prediction_timestamp=datetime(2024, 7, 1, tzinfo=UTC),
                risk_probability=0.85,
                risk_class=RiskClass.LOW,  # Inconsistent with 0.85
                prediction_interval_lower=0.80,
                prediction_interval_upper=0.90,
                model_version="test",
                feature_version="feat",
                data_quality_score=0.9,
            )

    def test_interval_must_bracket_point_estimate(self) -> None:
        """Lower bound must be <= risk_probability <= upper bound."""
        with pytest.raises(ValueError, match="prediction_interval_lower"):
            Prediction(
                plant_id=uuid.uuid4(),
                prediction_timestamp=datetime(2024, 7, 1, tzinfo=UTC),
                risk_probability=0.5,
                risk_class=RiskClass.MEDIUM,
                prediction_interval_lower=0.7,  # > 0.5 — invalid
                prediction_interval_upper=0.9,
                model_version="test",
                feature_version="feat",
                data_quality_score=0.9,
            )

    def test_inv004_naive_prediction_timestamp_rejected(self) -> None:
        """INV-004: Prediction timestamp must be UTC-aware."""
        with pytest.raises(ValueError, match="UTC-aware"):
            Prediction(
                plant_id=uuid.uuid4(),
                prediction_timestamp=datetime(2024, 7, 1),  # naive
                risk_probability=0.5,
                risk_class=RiskClass.MEDIUM,
                prediction_interval_lower=0.4,
                prediction_interval_upper=0.6,
                model_version="test",
                feature_version="feat",
                data_quality_score=0.9,
            )
