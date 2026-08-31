"""Tests for NEXUS Graph-Derived Features (Phase 2 — M14).

Verifies:
- All 7 graph features are properly extracted and populated.
- Invariant INV-001 (no temporal leakage) holds for graph features.
- Catalog metadata matches FeatureBuilder outputs.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT))

from nexus.features.builder import FeatureBuilder
from nexus.features.metadata import GRAPH_FEATURE_NAMES

UTC = timezone.utc


class TestGraphFeatures:
    """Test graph feature extraction in FeatureBuilder."""

    @pytest.fixture(scope="class")
    def ingested_data(self, tmp_path_factory: pytest.TempPathFactory) -> Path:
        """Run ingestion to a temp directory for feature tests."""
        tmp = tmp_path_factory.mktemp("data")
        from pipelines.ingestion.base import StorageAdapter
        from pipelines.ingestion.fixtures.generator import (
            generate_coal_stock_records,
            generate_disruption_events,
            generate_plant_registry,
            generate_weather_records,
        )

        storage = StorageAdapter(base_path=tmp)
        date_str = "2024-01-01"
        storage.write_silver(generate_plant_registry(), "power_plants", date_str)
        storage.write_silver(generate_coal_stock_records(), "fuel_inventory", date_str)
        storage.write_silver(generate_weather_records(), "weather_observations", date_str)
        storage.write_silver(generate_disruption_events(), "disruption_events", date_str)
        return tmp

    def test_all_7_graph_features_present(self, ingested_data: Path) -> None:
        builder = FeatureBuilder(data_dir=ingested_data, include_graph_features=True)
        row = builder.build(
            plant_id="plant-0000",
            as_of=datetime(2023, 7, 1, tzinfo=UTC),
        )

        for feat in GRAPH_FEATURE_NAMES:
            assert feat in row.features, f"Graph feature '{feat}' missing from row.features!"
            assert row.features[feat] is not None, f"Graph feature '{feat}' is None!"

    def test_graph_feature_values_sanity(self, ingested_data: Path) -> None:
        builder = FeatureBuilder(data_dir=ingested_data, include_graph_features=True)
        row = builder.build(
            plant_id="plant-0000",
            as_of=datetime(2023, 7, 1, tzinfo=UTC),
        )

        assert row.features["supplier_count"] >= 1
        assert row.features["alternative_route_count"] >= 0
        assert row.features["dependency_depth"] in (1, 2, 3)
        assert row.features["single_point_failure_score"] in (0.0, 1.0)
        assert row.features["downstream_impact_mw"] > 0.0
        assert 0.0 <= row.features["betweenness_centrality"] <= 1.0

    def test_no_temporal_leakage_with_graph_features(self, ingested_data: Path) -> None:
        """INV-001: graph features must not cause leakage."""
        builder = FeatureBuilder(data_dir=ingested_data, include_graph_features=True)
        row = builder.build(
            plant_id="plant-0001",
            as_of=datetime(2023, 6, 1, tzinfo=UTC),
        )
        leakage_violations = row.provenance.validate_no_leakage()
        assert leakage_violations == [], f"Leakage detected: {leakage_violations}"
