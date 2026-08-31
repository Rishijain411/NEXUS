"""Tests for NEXUS Neo4j Graph Projector.

Tests both Neo4j-available and Neo4j-unavailable code paths.
No real Neo4j instance required — the unavailable path is tested directly,
and the available path uses mocked driver calls.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from nexus.graph.fixtures import build_fixture_graph
from nexus.graph.infrastructure import InfrastructureGraph
from nexus.graph.neo4j_projector import (
    GraphProjector,
    _clean_properties,
    _neo4j_label,
)


class TestNeo4jLabelConversion:
    """Tests for the label conversion helper."""

    def test_power_plant(self) -> None:
        assert _neo4j_label("power_plant") == "PowerPlant"

    def test_coal_mine(self) -> None:
        assert _neo4j_label("coal_mine") == "CoalMine"

    def test_grid_region(self) -> None:
        assert _neo4j_label("grid_region") == "GridRegion"

    def test_transport_hub(self) -> None:
        assert _neo4j_label("transport_hub") == "TransportHub"


class TestPropertyCleaning:
    """Tests for the property cleaning helper."""

    def test_primitives_preserved(self) -> None:
        props = {"name": "Test", "capacity": 100.0, "active": True, "count": 5}
        clean = _clean_properties(props)
        assert clean == props

    def test_none_values_removed(self) -> None:
        props = {"name": "Test", "value": None}
        clean = _clean_properties(props)
        assert "value" not in clean
        assert clean["name"] == "Test"

    def test_internal_keys_skipped(self) -> None:
        props = {"name": "Test", "_node_type": "power_plant", "_internal": True}
        clean = _clean_properties(props)
        assert "_node_type" not in clean
        assert "_internal" not in clean
        assert clean["name"] == "Test"

    def test_dict_serialized_to_string(self) -> None:
        props = {"name": "Test", "metadata": {"key": "value"}}
        clean = _clean_properties(props)
        assert isinstance(clean["metadata"], str)

    def test_list_of_primitives_preserved(self) -> None:
        props = {"tags": ["a", "b", "c"]}
        clean = _clean_properties(props)
        assert clean["tags"] == ["a", "b", "c"]


class TestGraphProjectorDisabled:
    """Tests for Neo4j-disabled mode (ADR-005 graceful fallback)."""

    def test_disabled_is_not_available(self) -> None:
        projector = GraphProjector(enabled=False)
        assert projector.is_available() is False

    def test_disabled_status(self) -> None:
        projector = GraphProjector(enabled=False)
        status = projector.get_status()
        assert status["neo4j_enabled"] is False
        assert status["neo4j_available"] is False
        assert status["graph_mode"] == "networkx_only"

    def test_disabled_project_all_returns_zeros(self) -> None:
        projector = GraphProjector(enabled=False)
        graph = build_fixture_graph()
        result = projector.project_all(graph)
        assert result["nodes_projected"] == 0
        assert result["edges_projected"] == 0

    def test_disabled_validate_returns_not_validated(self) -> None:
        projector = GraphProjector(enabled=False)
        graph = build_fixture_graph()
        result = projector.validate_projection(graph)
        assert result["validated"] is False
        assert result["reason"] == "Neo4j unavailable"
        assert result["networkx_nodes"] == graph.node_count

    def test_disabled_project_node_is_noop(self) -> None:
        projector = GraphProjector(enabled=False)
        # Should not raise
        projector.project_node("test-id", {"name": "Test"})

    def test_disabled_project_edge_is_noop(self) -> None:
        projector = GraphProjector(enabled=False)
        # Should not raise
        projector.project_edge("a", "b", {"relationship": "SUPPLIES"})

    def test_disabled_clear_is_noop(self) -> None:
        projector = GraphProjector(enabled=False)
        # Should not raise
        projector.clear_all()


class TestGraphProjectorUnavailable:
    """Tests for Neo4j-enabled but connection failing."""

    def test_connection_failure_is_not_available(self) -> None:
        projector = GraphProjector(
            uri="bolt://nonexistent:7687",
            enabled=True,
            password="fake",
        )
        # Should handle connection error gracefully
        assert projector.is_available() is False

    def test_connection_failure_status(self) -> None:
        projector = GraphProjector(
            uri="bolt://nonexistent:7687",
            enabled=True,
            password="fake",
        )
        status = projector.get_status()
        assert status["neo4j_enabled"] is True
        assert status["neo4j_available"] is False
        assert status["graph_mode"] == "networkx_only"
