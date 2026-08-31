"""Tests for NEXUS InfrastructureGraph class."""

from __future__ import annotations

import uuid

import pytest

from nexus.graph.fixtures import build_fixture_graph, get_fixture_plant_id_map
from nexus.graph.infrastructure import InfrastructureGraph
from nexus.graph.schema import (
    CoalMineNode,
    GraphNode,
    GridRegionNode,
    NodeType,
    PowerPlantNode,
    RelationshipType,
)


class TestInfrastructureGraphBasic:
    """Basic node/edge CRUD operations."""

    def test_empty_graph(self) -> None:
        graph = InfrastructureGraph()
        assert graph.node_count == 0
        assert graph.edge_count == 0

    def test_add_node(self) -> None:
        graph = InfrastructureGraph()
        node = GraphNode(name="Test", node_type=NodeType.POWER_PLANT)
        graph.add_node(node)
        assert graph.node_count == 1

    def test_get_node(self) -> None:
        graph = InfrastructureGraph()
        node = GraphNode(name="Test", node_type=NodeType.POWER_PLANT)
        graph.add_node(node)
        retrieved = graph.get_node(node.id)
        assert retrieved is not None
        assert retrieved["name"] == "Test"

    def test_get_node_not_found(self) -> None:
        graph = InfrastructureGraph()
        assert graph.get_node(uuid.uuid4()) is None

    def test_remove_node(self) -> None:
        graph = InfrastructureGraph()
        node = GraphNode(name="Test", node_type=NodeType.POWER_PLANT)
        graph.add_node(node)
        assert graph.remove_node(node.id)
        assert graph.node_count == 0

    def test_remove_nonexistent_node(self) -> None:
        graph = InfrastructureGraph()
        assert graph.remove_node(uuid.uuid4()) is False

    def test_get_nodes_by_type(self) -> None:
        graph = InfrastructureGraph()
        plant = PowerPlantNode(
            name="Plant1", installed_capacity_mw=100, state="Bihar",
        )
        mine = CoalMineNode(name="Mine1")
        graph.add_node(plant)
        graph.add_node(mine)
        plants = graph.get_nodes_by_type(NodeType.POWER_PLANT)
        mines = graph.get_nodes_by_type(NodeType.COAL_MINE)
        assert len(plants) == 1
        assert len(mines) == 1

    def test_add_edge(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine1")
        plant = PowerPlantNode(
            name="Plant1", installed_capacity_mw=100, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)
        assert graph.edge_count == 1

    def test_add_edge_missing_source(self) -> None:
        graph = InfrastructureGraph()
        plant = PowerPlantNode(
            name="Plant1", installed_capacity_mw=100, state="Bihar",
        )
        graph.add_node(plant)
        with pytest.raises(ValueError, match="Source node"):
            graph.add_edge(uuid.uuid4(), plant.id, RelationshipType.SUPPLIES)

    def test_add_edge_missing_target(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine1")
        graph.add_node(mine)
        with pytest.raises(ValueError, match="Target node"):
            graph.add_edge(mine.id, uuid.uuid4(), RelationshipType.SUPPLIES)

    def test_get_edges_with_filter(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine1")
        plant = PowerPlantNode(
            name="Plant1", installed_capacity_mw=100, state="Bihar",
        )
        region = GridRegionNode(name="NR", region_code="NR")
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_node(region)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)
        graph.add_edge(plant.id, region.id, RelationshipType.DEPENDS_ON)

        supply_edges = graph.get_edges(relationship=RelationshipType.SUPPLIES)
        assert len(supply_edges) == 1

        depends_edges = graph.get_edges(relationship=RelationshipType.DEPENDS_ON)
        assert len(depends_edges) == 1


class TestInfrastructureGraphTraversal:
    """Tests for graph traversal methods."""

    def _build_chain(self) -> tuple[InfrastructureGraph, CoalMineNode, PowerPlantNode, GridRegionNode]:
        """Build a simple mine → plant → region chain."""
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine1")
        plant = PowerPlantNode(
            name="Plant1", installed_capacity_mw=100, state="Bihar",
        )
        region = GridRegionNode(name="NR", region_code="NR")
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_node(region)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)
        graph.add_edge(plant.id, region.id, RelationshipType.DEPENDS_ON)
        return graph, mine, plant, region

    def test_get_upstream(self) -> None:
        graph, mine, plant, region = self._build_chain()
        upstream = graph.get_upstream(plant.id)
        upstream_ids = {n["id"] for n in upstream}
        assert str(mine.id) in upstream_ids
        assert str(region.id) not in upstream_ids

    def test_get_downstream(self) -> None:
        graph, mine, plant, region = self._build_chain()
        downstream = graph.get_downstream(plant.id)
        downstream_ids = {n["id"] for n in downstream}
        assert str(region.id) in downstream_ids
        assert str(mine.id) not in downstream_ids

    def test_get_dependencies(self) -> None:
        graph, mine, plant, region = self._build_chain()
        deps = graph.get_dependencies(plant.id, depth=2)
        assert len(deps["nodes"]) == 3  # mine + plant + region
        roles = {n["role"] for n in deps["nodes"]}
        assert "center" in roles
        assert "upstream" in roles
        assert "downstream" in roles

    def test_get_upstream_nonexistent_node(self) -> None:
        graph = InfrastructureGraph()
        with pytest.raises(ValueError, match="not found"):
            graph.get_upstream(uuid.uuid4())


class TestInfrastructureGraphAnalysis:
    """Tests for graph analysis methods."""

    def test_single_point_of_failure(self) -> None:
        """A plant with exactly one supplier should flag that supplier as SPOF."""
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Only Mine")
        plant = PowerPlantNode(
            name="Dependent Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)

        spof = graph.find_single_points_of_failure()
        # Mine should be identified as SPOF (sole supplier)
        assert len(spof) >= 1

    def test_alternative_routes_zero(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine")
        plant = PowerPlantNode(
            name="Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)
        assert graph.compute_alternative_routes(plant.id) == 0

    def test_alternative_routes_one(self) -> None:
        graph = InfrastructureGraph()
        mine1 = CoalMineNode(name="Mine1")
        mine2 = CoalMineNode(name="Mine2")
        plant = PowerPlantNode(
            name="Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine1)
        graph.add_node(mine2)
        graph.add_node(plant)
        graph.add_edge(mine1.id, plant.id, RelationshipType.SUPPLIES)
        graph.add_edge(mine2.id, plant.id, RelationshipType.SUPPLIES)
        assert graph.compute_alternative_routes(plant.id) == 1

    def test_betweenness_centrality(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine")
        hub = GraphNode(name="Hub", node_type=NodeType.TRANSPORT_HUB)
        plant = PowerPlantNode(
            name="Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(hub)
        graph.add_node(plant)
        graph.add_edge(mine.id, hub.id, RelationshipType.TRANSPORTS_VIA)
        graph.add_edge(hub.id, plant.id, RelationshipType.SUPPLIES)

        centrality = graph.compute_betweenness_centrality()
        assert len(centrality) == 3
        # Hub should have highest centrality (it's the bridge)
        hub_centrality = centrality[str(hub.id)]
        assert hub_centrality > 0


class TestInfrastructureGraphSerialization:
    """Tests for graph serialization."""

    def test_to_dict_and_back(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine")
        plant = PowerPlantNode(
            name="Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)

        data = graph.to_dict()
        assert len(data["nodes"]) == 2
        assert len(data["edges"]) == 1

        restored = InfrastructureGraph.from_dict(data)
        assert restored.node_count == 2
        assert restored.edge_count == 1

    def test_summary(self) -> None:
        graph = InfrastructureGraph()
        mine = CoalMineNode(name="Mine")
        plant = PowerPlantNode(
            name="Plant", installed_capacity_mw=500, state="Bihar",
        )
        graph.add_node(mine)
        graph.add_node(plant)
        graph.add_edge(mine.id, plant.id, RelationshipType.SUPPLIES)

        summary = graph.summary()
        assert summary["total_nodes"] == 2
        assert summary["total_edges"] == 1
        assert "coal_mine" in summary["node_types"]
        assert "power_plant" in summary["node_types"]


class TestFixtureGraph:
    """Tests for the fixture graph builder."""

    def test_fixture_graph_loads(self) -> None:
        graph = build_fixture_graph()
        assert graph.node_count > 0
        assert graph.edge_count > 0

    def test_fixture_graph_has_minimum_assets(self) -> None:
        graph = build_fixture_graph()
        plants = graph.get_nodes_by_type(NodeType.POWER_PLANT)
        mines = graph.get_nodes_by_type(NodeType.COAL_MINE)
        hubs = graph.get_nodes_by_type(NodeType.TRANSPORT_HUB)
        regions = graph.get_nodes_by_type(NodeType.GRID_REGION)
        load_centers = graph.get_nodes_by_type(NodeType.LOAD_CENTER)

        assert len(plants) >= 15, f"Expected ≥15 plants, got {len(plants)}"
        assert len(mines) >= 5, f"Expected ≥5 mines, got {len(mines)}"
        assert len(hubs) >= 3, f"Expected ≥3 hubs, got {len(hubs)}"
        assert len(regions) >= 3, f"Expected ≥3 regions, got {len(regions)}"
        assert len(load_centers) >= 3, f"Expected ≥3 load centers, got {len(load_centers)}"

    def test_fixture_graph_has_supply_edges(self) -> None:
        graph = build_fixture_graph()
        supply_edges = graph.get_edges(relationship=RelationshipType.SUPPLIES)
        transport_edges = graph.get_edges(relationship=RelationshipType.TRANSPORTS_VIA)
        assert len(supply_edges) >= 10, f"Expected >=10 supply edges, got {len(supply_edges)}"
        # NetworkX DiGraph deduplicates edges by (u,v) pair, so unique
        # mine->hub transport routes may be fewer than supply chain definitions
        assert len(transport_edges) >= 5, f"Expected >=5 transport edges, got {len(transport_edges)}"

    def test_fixture_graph_has_grid_edges(self) -> None:
        graph = build_fixture_graph()
        depends_edges = graph.get_edges(relationship=RelationshipType.DEPENDS_ON)
        connects_edges = graph.get_edges(relationship=RelationshipType.CONNECTS_TO)
        assert len(depends_edges) >= 15  # Every plant → region
        assert len(connects_edges) >= 3   # Every region → load center

    def test_fixture_plant_id_map(self) -> None:
        id_map = get_fixture_plant_id_map()
        assert "plant-0000" in id_map
        assert "plant-0001" in id_map
        assert len(id_map) == 15

    def test_fixture_graph_repr(self) -> None:
        graph = build_fixture_graph()
        r = repr(graph)
        assert "InfrastructureGraph" in r
        assert "nodes=" in r
