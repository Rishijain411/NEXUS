"""Tests for NEXUS Cascade Propagation Engine."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest

from nexus.graph.cascade import (
    CascadeEngine,
    DisruptionEvent,
    DisruptionType,
)
from nexus.graph.cascade_config import CascadeConfig
from nexus.graph.fixtures import FIXTURE_MINES, build_fixture_graph
from nexus.graph.infrastructure import InfrastructureGraph
from nexus.graph.schema import (
    CoalMineNode,
    GridRegionNode,
    LoadCenterNode,
    PowerPlantNode,
    RelationshipType,
)


class TestCascadeEngineRules:
    """Unit tests for individual cascade propagation rules."""

    @pytest.fixture
    def mini_graph(self) -> InfrastructureGraph:
        """Create a simple 4-node chain: Mine -> Hub -> Plant -> Region."""
        graph = InfrastructureGraph()
        mine = CoalMineNode(
            id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
            name="Test Mine",
            capacity=10000000,
        )
        plant = PowerPlantNode(
            id=uuid.UUID("22222222-2222-2222-2222-222222222222"),
            name="Test Thermal Plant",
            installed_capacity_mw=2000.0,
            state="Madhya Pradesh",
            current_stock_days=10.0,
            critical_stock_threshold_days=7.0,
            daily_consumption_tonnes=20000.0,
        )
        region = GridRegionNode(
            id=uuid.UUID("33333333-3333-3333-3333-333333333333"),
            name="Test Grid Region",
            region_code="TR",
            peak_demand_mw=40000.0,
        )
        load = LoadCenterNode(
            id=uuid.UUID("44444444-4444-4444-4444-444444444444"),
            name="Test Metro",
            peak_demand_mw=5000.0,
        )

        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_node(region)
        graph.add_node(load)

        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES, capacity_tonnes_per_day=20000.0)
        graph.add_edge(plant.id, region.id, RelationshipType.DEPENDS_ON)
        graph.add_edge(region.id, load.id, RelationshipType.CONNECTS_TO, capacity_mw=10000.0)

        return graph

    def test_supply_reduction_rule(self, mini_graph: InfrastructureGraph) -> None:
        """Test rule: SUPPLY_REDUCTION -> INVENTORY_DECLINE."""
        engine = CascadeEngine()
        disruption = DisruptionEvent(
            node_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
            disruption_type=DisruptionType.SUPPLY_REDUCTION,
            magnitude=1.0,  # 100% loss
            duration_days=5.0,
            start_time=datetime.now(tz=timezone.utc),
        )

        result = engine.propagate(disruption, mini_graph)
        plant_aff = next(n for n in result.affected_nodes if str(n.node_id) == "22222222-2222-2222-2222-222222222222")

        # Initial stock was 10d, critical is 7d. Depletion rate is 1.0 d/d -> days to critical = 3.0d
        assert plant_aff.days_to_critical == 3.0
        assert plant_aff.estimated_stock_days == 5.0  # 10d - 5d = 5d

    def test_generation_reduction_tier_critical(self, mini_graph: InfrastructureGraph) -> None:
        """Test critical generation curtailment when days_to_critical < 3 days."""
        # Config with critical threshold = 3 days
        config = CascadeConfig(
            generation_reduction_critical_days=3.0,
            generation_reduction_critical_fraction=0.80,
        )
        engine = CascadeEngine(config)

        # Disruption causing fast depletion: current stock 8d, crit 7d -> days to crit = 1.0d (< 3.0)
        mini_graph._graph.nodes["22222222-2222-2222-2222-222222222222"]["current_stock_days"] = 8.0

        disruption = DisruptionEvent(
            node_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
            magnitude=1.0,
            duration_days=4.0,
            start_time=datetime.now(tz=timezone.utc),
        )

        result = engine.propagate(disruption, mini_graph)
        plant_aff = next(n for n in result.affected_nodes if str(n.node_id) == "22222222-2222-2222-2222-222222222222")
        assert plant_aff.impact_fraction == 0.80
        assert plant_aff.impact_value_mw == 1600.0  # 2000 MW * 0.8

    def test_grid_stress_rule(self, mini_graph: InfrastructureGraph) -> None:
        """Test rule: GENERATION_REDUCTION -> GRID_STRESS."""
        engine = CascadeEngine()
        disruption = DisruptionEvent(
            node_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
            magnitude=1.0,
            duration_days=4.0,
            start_time=datetime.now(tz=timezone.utc),
        )

        result = engine.propagate(disruption, mini_graph)
        region_aff = next(n for n in result.affected_nodes if str(n.node_id) == "33333333-3333-3333-3333-333333333333")
        assert region_aff.impact_type == "grid_stress"
        assert region_aff.impact_fraction > 0.0

    def test_explicit_assumptions_recorded(self, mini_graph: InfrastructureGraph) -> None:
        """Every cascade step must record explicit assumptions."""
        engine = CascadeEngine()
        disruption = DisruptionEvent(
            node_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
            magnitude=0.8,
            duration_days=4.0,
            start_time=datetime.now(tz=timezone.utc),
        )
        result = engine.propagate(disruption, mini_graph)

        assert len(result.model_assumptions) > 0
        for step in result.propagation_path:
            assert len(step.assumptions) > 0, f"Step from {step.from_node} to {step.to_node} has no assumptions!"
            assert len(step.evidence) > 0

    def test_depth_limiting(self, mini_graph: InfrastructureGraph) -> None:
        """Max depth constraint stops propagation early."""
        engine = CascadeEngine()
        disruption = DisruptionEvent(
            node_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
            magnitude=0.8,
            duration_days=4.0,
            start_time=datetime.now(tz=timezone.utc),
        )

        # Depth 1: Mine -> Plant only (stops before region and load center)
        res_depth_1 = engine.propagate(disruption, mini_graph, max_depth=1)
        node_ids_1 = {str(n.node_id) for n in res_depth_1.affected_nodes}
        assert "33333333-3333-3333-3333-333333333333" not in node_ids_1


class TestCascadeOnFixtureGraph:
    """Full cascade integration tests on the 32-node fixture graph."""

    def test_singrauli_disruption_cascade(self) -> None:
        graph = build_fixture_graph()
        target_mine = FIXTURE_MINES[0]  # Singrauli

        disruption = DisruptionEvent(
            node_id=target_mine.id,
            disruption_type=DisruptionType.SUPPLY_REDUCTION,
            magnitude=0.8,
            duration_days=4.0,
            start_time=datetime.now(tz=timezone.utc),
        )

        engine = CascadeEngine()
        result = engine.propagate(disruption, graph)

        assert len(result.affected_nodes) >= 5
        assert len(result.propagation_path) >= 4
        assert result.total_generation_impact_mw > 0.0
        assert len(result.timeline) > 0

    def test_timeline_structure(self) -> None:
        graph = build_fixture_graph()
        target_mine = FIXTURE_MINES[0]

        disruption = DisruptionEvent(
            node_id=target_mine.id,
            duration_days=5.0,
            magnitude=0.7,
            start_time=datetime.now(tz=timezone.utc),
        )

        engine = CascadeEngine()
        result = engine.propagate(disruption, graph)

        for pt in result.timeline:
            assert pt.timestamp.tzinfo is not None
            assert pt.total_generation_impact_mw >= 0.0
            assert pt.grid_stress_pct >= 0.0
