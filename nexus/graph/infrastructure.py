"""NEXUS Infrastructure Graph.

NetworkX-backed infrastructure dependency graph. This is the functional
graph baseline — all graph queries, cascade propagation, and scenario
simulation operate on this layer.

PostgreSQL remains the authoritative relational store.
Neo4j (when available) is a read-optimized projection only (ADR-005).
"""

from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import networkx as nx

from nexus.graph.schema import (
    GraphEdge,
    GraphNode,
    NodeType,
    RelationshipType,
)

logger = logging.getLogger(__name__)


class InfrastructureGraph:
    """Infrastructure dependency graph backed by NetworkX DiGraph.

    This class wraps a NetworkX directed graph with domain-aware methods
    for querying infrastructure dependencies, supply chains, and
    single points of failure.

    Usage:
        graph = InfrastructureGraph()
        graph.add_node(PowerPlantNode(...))
        graph.add_edge(mine_id, plant_id, RelationshipType.SUPPLIES, capacity_tonnes_per_day=5000)
        upstream = graph.get_upstream(plant_id)
    """

    def __init__(self) -> None:
        self._graph: nx.DiGraph = nx.DiGraph()
        self._created_at: datetime = datetime.now(tz=timezone.utc)

    # ─────────────────────────────────────────────────────────────
    # Properties
    # ─────────────────────────────────────────────────────────────

    @property
    def graph(self) -> nx.DiGraph:
        """Access the underlying NetworkX DiGraph."""
        return self._graph

    @property
    def node_count(self) -> int:
        """Total number of nodes in the graph."""
        return self._graph.number_of_nodes()

    @property
    def edge_count(self) -> int:
        """Total number of edges in the graph."""
        return self._graph.number_of_edges()

    @property
    def created_at(self) -> datetime:
        """UTC timestamp when this graph was created."""
        return self._created_at

    # ─────────────────────────────────────────────────────────────
    # Node Operations
    # ─────────────────────────────────────────────────────────────

    def add_node(self, entity: GraphNode) -> None:
        """Add a node to the graph with all its attributes.

        If a node with the same ID exists, it will be updated.

        Args:
            entity: A GraphNode (or subclass) instance.
        """
        node_id = str(entity.id)
        attrs = entity.model_dump(mode="json")
        attrs["_node_type"] = entity.node_type.value
        self._graph.add_node(node_id, **attrs)

    def get_node(self, node_id: uuid.UUID | str) -> dict[str, Any] | None:
        """Get node attributes by ID.

        Args:
            node_id: UUID or string ID of the node.

        Returns:
            Dictionary of node attributes, or None if not found.
        """
        str_id = str(node_id)
        if str_id in self._graph:
            return dict(self._graph.nodes[str_id])
        return None

    def get_nodes_by_type(self, node_type: NodeType) -> list[dict[str, Any]]:
        """Get all nodes of a specific type.

        Args:
            node_type: The NodeType to filter by.

        Returns:
            List of node attribute dictionaries.
        """
        return [
            {**data, "id": nid}
            for nid, data in self._graph.nodes(data=True)
            if data.get("_node_type") == node_type.value
        ]

    def remove_node(self, node_id: uuid.UUID | str) -> bool:
        """Remove a node and all its incident edges.

        Args:
            node_id: UUID or string ID of the node.

        Returns:
            True if the node was removed, False if it didn't exist.
        """
        str_id = str(node_id)
        if str_id in self._graph:
            self._graph.remove_node(str_id)
            return True
        return False

    # ─────────────────────────────────────────────────────────────
    # Edge Operations
    # ─────────────────────────────────────────────────────────────

    def add_edge(
        self,
        source_id: uuid.UUID | str,
        target_id: uuid.UUID | str,
        relationship: RelationshipType,
        **props: Any,
    ) -> None:
        """Add a typed edge between two nodes.

        Args:
            source_id: UUID or string ID of the source node.
            target_id: UUID or string ID of the target node.
            relationship: The relationship type for this edge.
            **props: Additional edge properties (capacity, distance_km, etc.).
        """
        src = str(source_id)
        tgt = str(target_id)
        if src not in self._graph:
            raise ValueError(f"Source node '{src}' not found in graph")
        if tgt not in self._graph:
            raise ValueError(f"Target node '{tgt}' not found in graph")

        edge_key = f"{relationship.value}"
        self._graph.add_edge(
            src, tgt,
            relationship=relationship.value,
            _edge_key=edge_key,
            **props,
        )

    def add_edge_from_model(self, edge: GraphEdge) -> None:
        """Add an edge from a GraphEdge Pydantic model.

        Args:
            edge: A GraphEdge (or subclass) instance.
        """
        src = str(edge.source_id)
        tgt = str(edge.target_id)
        attrs = edge.model_dump(mode="json", exclude={"source_id", "target_id"})
        if src not in self._graph:
            raise ValueError(f"Source node '{src}' not found in graph")
        if tgt not in self._graph:
            raise ValueError(f"Target node '{tgt}' not found in graph")

        self._graph.add_edge(src, tgt, **attrs)

    def get_edges(
        self,
        source_id: uuid.UUID | str | None = None,
        target_id: uuid.UUID | str | None = None,
        relationship: RelationshipType | None = None,
    ) -> list[dict[str, Any]]:
        """Query edges with optional filters.

        Args:
            source_id: Filter by source node.
            target_id: Filter by target node.
            relationship: Filter by relationship type.

        Returns:
            List of edge attribute dictionaries including source_id and target_id.
        """
        results: list[dict[str, Any]] = []
        for u, v, data in self._graph.edges(data=True):
            if source_id and str(source_id) != u:
                continue
            if target_id and str(target_id) != v:
                continue
            if relationship and data.get("relationship") != relationship.value:
                continue
            results.append({"source_id": u, "target_id": v, **data})
        return results

    # ─────────────────────────────────────────────────────────────
    # Graph Traversal
    # ─────────────────────────────────────────────────────────────

    def get_dependencies(
        self, node_id: uuid.UUID | str, depth: int = 2
    ) -> dict[str, Any]:
        """Get all dependencies of a node up to a given depth.

        Returns a subgraph containing the node and all nodes reachable
        within `depth` hops in both directions.

        Args:
            node_id: The node to find dependencies for.
            depth: Maximum traversal depth (default 2).

        Returns:
            Dictionary with 'nodes' and 'edges' keys.
        """
        str_id = str(node_id)
        if str_id not in self._graph:
            raise ValueError(f"Node '{str_id}' not found in graph")

        # Collect all reachable nodes within depth (both directions)
        upstream_nodes = set()
        downstream_nodes = set()

        # BFS upstream (predecessors)
        frontier = {str_id}
        for _ in range(depth):
            next_frontier: set[str] = set()
            for n in frontier:
                for pred in self._graph.predecessors(n):
                    if pred not in upstream_nodes and pred != str_id:
                        upstream_nodes.add(pred)
                        next_frontier.add(pred)
            frontier = next_frontier

        # BFS downstream (successors)
        frontier = {str_id}
        for _ in range(depth):
            next_frontier = set()
            for n in frontier:
                for succ in self._graph.successors(n):
                    if succ not in downstream_nodes and succ != str_id:
                        downstream_nodes.add(succ)
                        next_frontier.add(succ)
            frontier = next_frontier

        all_nodes = {str_id} | upstream_nodes | downstream_nodes
        subgraph = self._graph.subgraph(all_nodes)

        nodes = []
        for nid, data in subgraph.nodes(data=True):
            role = "center"
            if nid in upstream_nodes:
                role = "upstream"
            elif nid in downstream_nodes:
                role = "downstream"
            nodes.append({"id": nid, "role": role, **data})

        edges = [
            {"source_id": u, "target_id": v, **data}
            for u, v, data in subgraph.edges(data=True)
        ]

        return {"nodes": nodes, "edges": edges}

    def get_upstream(self, node_id: uuid.UUID | str) -> list[dict[str, Any]]:
        """Get all upstream (supplier) nodes for a given node.

        Traverses all predecessors recursively.

        Args:
            node_id: The node to find suppliers for.

        Returns:
            List of upstream node attribute dictionaries.
        """
        str_id = str(node_id)
        if str_id not in self._graph:
            raise ValueError(f"Node '{str_id}' not found in graph")

        ancestors = nx.ancestors(self._graph, str_id)
        return [
            {"id": nid, **self._graph.nodes[nid]}
            for nid in ancestors
        ]

    def get_downstream(self, node_id: uuid.UUID | str) -> list[dict[str, Any]]:
        """Get all downstream (dependent) nodes for a given node.

        Traverses all successors recursively.

        Args:
            node_id: The node to find dependents for.

        Returns:
            List of downstream node attribute dictionaries.
        """
        str_id = str(node_id)
        if str_id not in self._graph:
            raise ValueError(f"Node '{str_id}' not found in graph")

        descendants = nx.descendants(self._graph, str_id)
        return [
            {"id": nid, **self._graph.nodes[nid]}
            for nid in descendants
        ]

    # ─────────────────────────────────────────────────────────────
    # Analysis
    # ─────────────────────────────────────────────────────────────

    def find_single_points_of_failure(self) -> list[str]:
        """Find nodes whose removal disconnects critical supply chains.

        A node is a single point of failure if:
        1. It is the only supplier for any power plant, OR
        2. Its removal increases the number of connected components
           (articulation point in the undirected view).

        Returns:
            List of node IDs that are single points of failure.
        """
        spof_nodes: set[str] = set()

        # Check each plant: if it has exactly 1 incoming SUPPLIES edge
        plant_nodes = self.get_nodes_by_type(NodeType.POWER_PLANT)
        for plant in plant_nodes:
            plant_id = plant["id"]
            suppliers: list[str] = []
            for pred in self._graph.predecessors(plant_id):
                edge_data = self._graph.edges[pred, plant_id]
                rel = edge_data.get("relationship", "")
                if rel in (
                    RelationshipType.SUPPLIES.value,
                    RelationshipType.TRANSPORTS_VIA.value,
                ):
                    suppliers.append(pred)
            if len(suppliers) == 1:
                spof_nodes.add(suppliers[0])

        # Check for articulation points in the undirected view
        undirected = self._graph.to_undirected()
        try:
            articulation_pts = list(nx.articulation_points(undirected))
            spof_nodes.update(articulation_pts)
        except nx.NetworkXError:
            # Graph may not be connected — find articulation points per component
            for component in nx.connected_components(undirected):
                if len(component) > 2:
                    subgraph = undirected.subgraph(component)
                    articulation_pts = list(nx.articulation_points(subgraph))
                    spof_nodes.update(articulation_pts)

        return sorted(spof_nodes)

    def compute_alternative_routes(self, node_id: uuid.UUID | str) -> int:
        """Count the number of alternative routes for a given node.

        An alternative route exists if removing the primary supply edge
        still leaves a path from any supplier to this node.

        Args:
            node_id: The node to check alternatives for.

        Returns:
            Number of alternative supply paths.
        """
        str_id = str(node_id)
        if str_id not in self._graph:
            raise ValueError(f"Node '{str_id}' not found in graph")

        predecessors = list(self._graph.predecessors(str_id))
        if len(predecessors) <= 1:
            return 0

        # Count distinct paths from different source types
        alternative_count = 0
        for pred in predecessors:
            # Check if this predecessor provides a distinct supply path
            edge_data = self._graph.edges[pred, str_id]
            if edge_data.get("relationship") in (
                RelationshipType.SUPPLIES.value,
                RelationshipType.TRANSPORTS_VIA.value,
            ):
                alternative_count += 1

        # Alternatives = total supply paths - 1 (the primary one)
        return max(0, alternative_count - 1)

    def compute_betweenness_centrality(self) -> dict[str, float]:
        """Compute betweenness centrality for all nodes.

        Betweenness centrality measures how often a node lies on the
        shortest path between other nodes. Higher values indicate
        more critical infrastructure nodes.

        Returns:
            Dictionary mapping node IDs to normalized centrality values.
        """
        return nx.betweenness_centrality(self._graph, normalized=True)

    # ─────────────────────────────────────────────────────────────
    # Serialization
    # ─────────────────────────────────────────────────────────────

    def to_dict(self) -> dict[str, Any]:
        """Serialize the graph to a dictionary.

        Returns:
            Dictionary with 'nodes', 'edges', and 'metadata' keys.
        """
        nodes = []
        for nid, data in self._graph.nodes(data=True):
            nodes.append({"id": nid, **data})

        edges = []
        for u, v, data in self._graph.edges(data=True):
            edges.append({"source_id": u, "target_id": v, **data})

        return {
            "nodes": nodes,
            "edges": edges,
            "metadata": {
                "node_count": self.node_count,
                "edge_count": self.edge_count,
                "created_at": self._created_at.isoformat(),
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InfrastructureGraph":
        """Deserialize a graph from a dictionary.

        Args:
            data: Dictionary with 'nodes' and 'edges' keys.

        Returns:
            A new InfrastructureGraph instance.
        """
        graph = cls()
        for node_data in data.get("nodes", []):
            node_id = node_data.pop("id", None)
            if node_id:
                graph._graph.add_node(str(node_id), **node_data)

        for edge_data in data.get("edges", []):
            src = edge_data.pop("source_id", None)
            tgt = edge_data.pop("target_id", None)
            if src and tgt:
                graph._graph.add_edge(str(src), str(tgt), **edge_data)

        return graph

    # ─────────────────────────────────────────────────────────────
    # Summary
    # ─────────────────────────────────────────────────────────────

    def summary(self) -> dict[str, Any]:
        """Generate a summary of the graph structure.

        Returns:
            Dictionary with node/edge counts by type.
        """
        node_type_counts: dict[str, int] = defaultdict(int)
        for _, data in self._graph.nodes(data=True):
            nt = data.get("_node_type", "unknown")
            node_type_counts[nt] += 1

        edge_type_counts: dict[str, int] = defaultdict(int)
        for _, _, data in self._graph.edges(data=True):
            rt = data.get("relationship", "unknown")
            edge_type_counts[rt] += 1

        return {
            "total_nodes": self.node_count,
            "total_edges": self.edge_count,
            "node_types": dict(node_type_counts),
            "edge_types": dict(edge_type_counts),
            "created_at": self._created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return (
            f"InfrastructureGraph(nodes={self.node_count}, "
            f"edges={self.edge_count})"
        )
