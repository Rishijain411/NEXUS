"""Tests for NEXUS Infrastructure Graph Validators."""

from __future__ import annotations

import uuid

import pytest

from nexus.graph.fixtures import build_fixture_graph
from nexus.graph.infrastructure import InfrastructureGraph
from nexus.graph.schema import (
    CoalMineNode,
    GraphNode,
    GridRegionNode,
    NodeType,
    PowerPlantNode,
    RelationshipType,
)
from nexus.graph.validators import (
    ValidationSeverity,
    validate_graph,
    validate_no_disconnected_critical_assets,
    validate_no_impossible_edges,
    validate_no_orphan_plants,
    validate_self_loops,
    ValidationReport,
)


def _make_report(graph: InfrastructureGraph) -> ValidationReport:
    """Helper to create a fresh report."""
    return ValidationReport(
        graph_node_count=graph.node_count,
        graph_edge_count=graph.edge_count,
    )


class TestOrphanPlantValidation:
    """Tests for the no_orphan_plants rule."""

    def test_plant_with_supplier_passes(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine")
        plant = PowerPlantNode(
            name="Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)

        report = _make_report(graph)
        validate_no_orphan_plants(graph, report)
        critical = [f for f in report.findings if f.severity == ValidationSeverity.CRITICAL]
        assert len(critical) == 0

    def test_orphan_plant_fails(self) -> None:
        graph = InfrastructureGraph()
        plant = PowerPlantNode(
            name="Lonely Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(plant)

        report = _make_report(graph)
        validate_no_orphan_plants(graph, report)
        critical = [f for f in report.findings if f.severity == ValidationSeverity.CRITICAL]
        assert len(critical) == 1
        assert "no incoming" in critical[0].message


class TestImpossibleEdgeValidation:
    """Tests for the no_impossible_edges rule."""

    def test_valid_supply_edge_passes(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine")
        plant = PowerPlantNode(
            name="Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)

        report = _make_report(graph)
        validate_no_impossible_edges(graph, report)
        critical = [f for f in report.findings if f.severity == ValidationSeverity.CRITICAL]
        assert len(critical) == 0


class TestDisconnectedAssetValidation:
    """Tests for the no_disconnected_critical_assets rule."""

    def test_connected_asset_passes(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine")
        plant = PowerPlantNode(
            name="Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)

        report = _make_report(graph)
        validate_no_disconnected_critical_assets(graph, report)
        critical = [f for f in report.findings if f.severity == ValidationSeverity.CRITICAL]
        assert len(critical) == 0

    def test_disconnected_plant_fails(self) -> None:
        graph = InfrastructureGraph()
        plant = PowerPlantNode(
            name="Isolated Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(plant)

        report = _make_report(graph)
        validate_no_disconnected_critical_assets(graph, report)
        critical = [f for f in report.findings if f.severity == ValidationSeverity.CRITICAL]
        assert len(critical) == 1


class TestSelfLoopValidation:
    """Tests for the no_self_loops rule."""

    def test_self_loop_detected(self) -> None:
        graph = InfrastructureGraph()
        node = GraphNode(name="Loopy", node_type=NodeType.TRANSPORT_HUB)
        graph.add_node(node)
        # Directly add self-loop via NetworkX
        graph.graph.add_edge(str(node.id), str(node.id), relationship="CONNECTS_TO")

        report = _make_report(graph)
        validate_self_loops(graph, report)
        critical = [f for f in report.findings if f.severity == ValidationSeverity.CRITICAL]
        assert len(critical) == 1


class TestFullValidation:
    """Tests for the full validate_graph function."""

    def test_fixture_graph_validates(self) -> None:
        """The fixture graph should pass validation with 0 critical errors."""
        graph = build_fixture_graph()
        report = validate_graph(graph)
        assert report.passed, (
            f"Fixture graph validation failed with {report.critical_count} critical errors: "
            + "; ".join(
                f.message for f in report.findings
                if f.severity == ValidationSeverity.CRITICAL
            )
        )

    def test_validation_report_has_info(self) -> None:
        graph = build_fixture_graph()
        report = validate_graph(graph)
        assert report.info_count > 0  # At least the summary info

    def test_validation_report_counts(self) -> None:
        graph = build_fixture_graph()
        report = validate_graph(graph)
        total = report.critical_count + report.warning_count + report.info_count
        assert total == len(report.findings)
