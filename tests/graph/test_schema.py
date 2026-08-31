"""Tests for NEXUS Infrastructure Graph Schema models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest

from nexus.graph.schema import (
    CoalMineNode,
    ConnectsToEdge,
    GraphEdge,
    GraphNode,
    GridRegionNode,
    LoadCenterNode,
    NodeType,
    PowerPlantNode,
    RelationshipType,
    SuppliesEdge,
    TransportHubNode,
    WeatherHazardNode,
)


class TestGraphNode:
    """Tests for the base GraphNode model."""

    def test_create_minimal_node(self) -> None:
        node = GraphNode(
            name="Test Node",
            node_type=NodeType.POWER_PLANT,
        )
        assert node.name == "Test Node"
        assert node.node_type == NodeType.POWER_PLANT
        assert node.is_active is True
        assert node.data_quality_score == 1.0
        assert node.id is not None

    def test_utc_timestamp_required(self) -> None:
        """INV-004: timestamps must be UTC-aware."""
        with pytest.raises(ValueError, match="INV-004"):
            GraphNode(
                name="Test",
                node_type=NodeType.POWER_PLANT,
                last_updated=datetime(2024, 1, 1),  # naive — should fail
            )

    def test_utc_timestamp_accepted(self) -> None:
        node = GraphNode(
            name="Test",
            node_type=NodeType.POWER_PLANT,
            last_updated=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )
        assert node.last_updated.tzinfo is not None


class TestPowerPlantNode:
    """Tests for PowerPlantNode."""

    def test_create_plant(self) -> None:
        plant = PowerPlantNode(
            name="NTPC Vindhyachal",
            installed_capacity_mw=4760,
            state="Madhya Pradesh",
            latitude=24.11,
            longitude=82.67,
        )
        assert plant.node_type == NodeType.POWER_PLANT
        assert plant.installed_capacity_mw == 4760
        assert plant.normative_stock_days == 30.0
        assert plant.critical_stock_threshold_days == 7.0

    def test_capacity_must_be_positive(self) -> None:
        with pytest.raises(ValueError):
            PowerPlantNode(
                name="Bad Plant",
                installed_capacity_mw=-100,
                state="Madhya Pradesh",
            )


class TestCoalMineNode:
    """Tests for CoalMineNode."""

    def test_create_mine(self) -> None:
        mine = CoalMineNode(
            name="Singrauli Coalfield",
            annual_capacity_mt=80.0,
            mine_type="opencast",
            operator="NCL",
            latitude=24.20,
            longitude=82.60,
        )
        assert mine.node_type == NodeType.COAL_MINE
        assert mine.annual_capacity_mt == 80.0


class TestTransportHubNode:
    """Tests for TransportHubNode."""

    def test_create_hub(self) -> None:
        hub = TransportHubNode(
            name="Singrauli Junction",
            hub_type="rail_junction",
        )
        assert hub.node_type == NodeType.TRANSPORT_HUB


class TestGridRegionNode:
    """Tests for GridRegionNode."""

    def test_create_region(self) -> None:
        region = GridRegionNode(
            name="Northern Region",
            region_code="NR",
            peak_demand_mw=65000,
        )
        assert region.node_type == NodeType.GRID_REGION
        assert region.region_code == "NR"


class TestLoadCenterNode:
    """Tests for LoadCenterNode."""

    def test_create_load_center(self) -> None:
        lc = LoadCenterNode(
            name="Delhi NCR",
            peak_demand_mw=8000,
            population_millions=32.0,
        )
        assert lc.node_type == NodeType.LOAD_CENTER


class TestWeatherHazardNode:
    """Tests for WeatherHazardNode."""

    def test_create_hazard(self) -> None:
        hazard = WeatherHazardNode(
            name="Cyclone Amphan",
            hazard_type="cyclone",
            severity=0.9,
            radius_km=300,
        )
        assert hazard.node_type == NodeType.WEATHER_HAZARD
        assert hazard.severity == 0.9


class TestGraphEdge:
    """Tests for graph edge models."""

    def test_create_base_edge(self) -> None:
        edge = GraphEdge(
            source_id=uuid.uuid4(),
            target_id=uuid.uuid4(),
            relationship=RelationshipType.SUPPLIES,
        )
        assert edge.reliability_score == 1.0
        assert edge.confidence == 1.0

    def test_supplies_edge(self) -> None:
        edge = SuppliesEdge(
            source_id=uuid.uuid4(),
            target_id=uuid.uuid4(),
            capacity_tonnes_per_day=5000,
        )
        assert edge.relationship == RelationshipType.SUPPLIES
        assert edge.capacity_tonnes_per_day == 5000

    def test_connects_to_edge(self) -> None:
        edge = ConnectsToEdge(
            source_id=uuid.uuid4(),
            target_id=uuid.uuid4(),
            capacity_mw=15000,
        )
        assert edge.relationship == RelationshipType.CONNECTS_TO
        assert edge.capacity_mw == 15000

    def test_edge_timestamp_utc_validation(self) -> None:
        """INV-004: Edge timestamps must be UTC-aware."""
        with pytest.raises(ValueError, match="INV-004"):
            GraphEdge(
                source_id=uuid.uuid4(),
                target_id=uuid.uuid4(),
                relationship=RelationshipType.SUPPLIES,
                effective_from=datetime(2024, 1, 1),  # naive
            )


class TestNodeTypeEnum:
    """Tests for NodeType enum."""

    def test_all_types_exist(self) -> None:
        expected = {
            "power_plant", "coal_mine", "rail_segment", "road_segment",
            "transport_hub", "grid_region", "load_center", "weather_hazard",
        }
        actual = {t.value for t in NodeType}
        assert actual == expected


class TestRelationshipTypeEnum:
    """Tests for RelationshipType enum."""

    def test_all_types_exist(self) -> None:
        expected = {
            "SUPPLIES", "TRANSPORTS_VIA", "DEPENDS_ON", "CONNECTS_TO",
            "LOCATED_IN", "POTENTIALLY_AFFECTS", "ALTERNATIVE_TO",
        }
        actual = {t.value for t in RelationshipType}
        assert actual == expected
