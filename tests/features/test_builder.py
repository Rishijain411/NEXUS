"""Feature builder and temporal leakage tests.

These tests enforce INV-001: no future observation may appear in features.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT))


UTC = timezone.utc


class TestFeatureBuilder:
    """Test FeatureBuilder with Silver-layer data."""

    @pytest.fixture(scope="class")
    def ingested_data(self, tmp_path_factory: pytest.TempPathFactory) -> Path:
        """Run ingestion to a temp directory for feature tests."""
        tmp = tmp_path_factory.mktemp("data")
        from pipelines.ingestion.base import StorageAdapter
        from pipelines.ingestion.fixtures.generator import (
            generate_coal_stock_records,
            generate_weather_records,
            generate_plant_registry,
            generate_disruption_events,
        )

        storage = StorageAdapter(base_path=tmp)
        date_str = "2024-01-01"
        storage.write_silver(generate_plant_registry(), "power_plants", date_str)
        storage.write_silver(generate_coal_stock_records(), "fuel_inventory", date_str)
        storage.write_silver(generate_weather_records(), "weather_observations", date_str)
        storage.write_silver(generate_disruption_events(), "disruption_events", date_str)
        return tmp

    def test_build_returns_feature_row(self, ingested_data: Path) -> None:
        from nexus.features.builder import FeatureBuilder
        builder = FeatureBuilder(data_dir=ingested_data)
        row = builder.build(
            plant_id="plant-0000",
            as_of=datetime(2023, 7, 1, tzinfo=UTC),
        )
        assert row.plant_id == "plant-0000"
        assert row.as_of_timestamp == datetime(2023, 7, 1, tzinfo=UTC)
        assert isinstance(row.features, dict)
        assert "coal_stock_days" in row.features
        assert "rainfall_7d_mm" in row.features
        assert "season_quarter" in row.features

    def test_season_quarter_correct(self, ingested_data: Path) -> None:
        from nexus.features.builder import FeatureBuilder
        builder = FeatureBuilder(data_dir=ingested_data)

        row_q1 = builder.build("plant-0000", datetime(2023, 2, 15, tzinfo=UTC))
        row_q3 = builder.build("plant-0000", datetime(2023, 8, 15, tzinfo=UTC))

        assert row_q1.features["season_quarter"] == 1
        assert row_q3.features["season_quarter"] == 3

    def test_inv004_naive_as_of_rejected(self, ingested_data: Path) -> None:
        """INV-004: FeatureBuilder must reject timezone-naive as_of."""
        from nexus.features.builder import FeatureBuilder
        builder = FeatureBuilder(data_dir=ingested_data)
        with pytest.raises(ValueError, match="UTC-aware"):
            builder.build("plant-0000", datetime(2023, 7, 1))  # naive


class TestNoFutureDataInFeatures:
    """INV-001: No future observation may appear in any training feature.

    This is THE critical leakage test. If this fails, training data is corrupted.
    """

    @pytest.fixture(scope="class")
    def ingested_data(self, tmp_path_factory: pytest.TempPathFactory) -> Path:
        tmp = tmp_path_factory.mktemp("data_leakage")
        from pipelines.ingestion.base import StorageAdapter
        from pipelines.ingestion.fixtures.generator import (
            generate_coal_stock_records,
            generate_weather_records,
            generate_plant_registry,
            generate_disruption_events,
        )
        storage = StorageAdapter(base_path=tmp)
        date_str = "2024-01-01"
        storage.write_silver(generate_plant_registry(), "power_plants", date_str)
        storage.write_silver(generate_coal_stock_records(), "fuel_inventory", date_str)
        storage.write_silver(generate_weather_records(), "weather_observations", date_str)
        storage.write_silver(generate_disruption_events(), "disruption_events", date_str)
        return tmp

    def test_no_future_data_in_features(self, ingested_data: Path) -> None:
        """INV-001: No source observation may have observed_at > as_of."""
        from nexus.features.builder import FeatureBuilder

        builder = FeatureBuilder(data_dir=ingested_data)
        as_of = datetime(2023, 6, 1, tzinfo=UTC)

        row = builder.build(plant_id="plant-0000", as_of=as_of)

        # THE CRITICAL ASSERTION: No source observation is in the future
        violations = row.provenance.validate_no_leakage()
        assert violations == [], (
            f"TEMPORAL LEAKAGE DETECTED (INV-001 violation):\n"
            + "\n".join(violations)
        )

    def test_no_future_data_multiple_plants(self, ingested_data: Path) -> None:
        """Run leakage check across 5 plants and 3 time points."""
        from nexus.features.builder import FeatureBuilder

        builder = FeatureBuilder(data_dir=ingested_data)
        plant_ids = [f"plant-{i:04d}" for i in range(5)]
        test_dates = [
            datetime(2022, 6, 1, tzinfo=UTC),
            datetime(2022, 12, 1, tzinfo=UTC),
            datetime(2023, 6, 1, tzinfo=UTC),
        ]

        all_violations: list[str] = []
        for plant_id in plant_ids:
            for as_of in test_dates:
                row = builder.build(plant_id=plant_id, as_of=as_of)
                violations = row.provenance.validate_no_leakage()
                all_violations.extend(violations)

        assert all_violations == [], (
            f"INV-001 VIOLATION across {len(plant_ids)} plants: "
            f"{len(all_violations)} leakage case(s)."
        )


class TestChronologicalSplit:
    """Decision 003: Time-based splits must be chronological."""

    def test_split_is_chronological(self) -> None:
        from models.training.train import chronological_split
        import random

        # Create records with dates across 2 years (2022-2023)
        records = [
            {
                "as_of": f"{2022 if m <= 12 else 2023}-{(m if m <= 12 else m - 12):02d}-01T00:00:00+00:00",
                "target": 0,
            }
            for m in range(1, 25)
        ]
        # Shuffle to test that split re-sorts
        shuffled = records.copy()
        random.shuffle(shuffled)

        train, val, test, train_end, val_start, test_start = chronological_split(
            shuffled, date_field="as_of"
        )

        # Training data must all be before validation start
        for r in train:
            assert r["as_of"] < val_start.isoformat(), (
                "CHRONOLOGICAL SPLIT VIOLATION: training record is newer than val_start"
            )

        # Validation data must all be before test start
        for r in val:
            assert r["as_of"] < test_start.isoformat(), (
                "CHRONOLOGICAL SPLIT VIOLATION: val record is newer than test_start"
            )

    def test_no_overlap_between_splits(self) -> None:
        from models.training.train import chronological_split

        records = [
            {
                "as_of": f"{2022 if m <= 12 else 2023}-{(m if m <= 12 else m - 12):02d}-01T00:00:00+00:00",
                "target": 0,
            }
            for m in range(1, 25)
        ]
        train, val, test, _, _, _ = chronological_split(records, date_field="as_of")

        train_dates = {r["as_of"] for r in train}
        val_dates = {r["as_of"] for r in val}
        test_dates_set = {r["as_of"] for r in test}

        assert not train_dates & val_dates, "Train/Val overlap"
        assert not val_dates & test_dates_set, "Val/Test overlap"
        assert not train_dates & test_dates_set, "Train/Test overlap"
