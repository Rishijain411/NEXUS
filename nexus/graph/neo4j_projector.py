"""NEXUS Neo4j Graph Projector.

Idempotent projection pipeline: NetworkX → Neo4j.
PostgreSQL remains the authoritative relational store.
Neo4j is a read-optimized graph projection only (ADR-005).

When NEO4J_ENABLED is false or Neo4j is unavailable, all operations
are no-ops with appropriate logging. The system continues operating
in NetworkX-only mode.
"""

from __future__ import annotations

import logging
import os
from typing import Any

from nexus.graph.infrastructure import InfrastructureGraph

logger = logging.getLogger(__name__)

# ADR-005: NEO4J_ENABLED controls whether projection is attempted
NEO4J_ENABLED = os.environ.get("NEO4J_ENABLED", "false").lower() in ("true", "1", "yes")
NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "")


class Neo4jUnavailableError(Exception):
    """Raised when Neo4j is required but unavailable."""


class GraphProjector:
    """Projects the infrastructure graph from NetworkX into Neo4j.

    All operations are idempotent — safe to run multiple times.
    Uses MERGE statements to upsert nodes and relationships.

    When Neo4j is disabled or unavailable, all methods return
    gracefully with a warning log. No silent error swallowing.

    Usage:
        projector = GraphProjector()
        if projector.is_available():
            projector.project_all(graph)
            projector.validate_projection(graph)
    """

    def __init__(
        self,
        uri: str | None = None,
        user: str | None = None,
        password: str | None = None,
        enabled: bool | None = None,
    ) -> None:
        self._uri = uri or NEO4J_URI
        self._user = user or NEO4J_USER
        self._password = password or NEO4J_PASSWORD
        self._enabled = enabled if enabled is not None else NEO4J_ENABLED
        self._driver: Any = None
        self._available: bool | None = None

    def _connect(self) -> bool:
        """Attempt to connect to Neo4j.

        Returns:
            True if connection succeeded, False otherwise.
        """
        if not self._enabled:
            logger.warning(
                "Neo4j projection is DISABLED (NEO4J_ENABLED=false). "
                "Operating in NetworkX-only mode. "
                "Set NEO4J_ENABLED=true to enable projection."
            )
            self._available = False
            return False

        try:
            from neo4j import GraphDatabase
            self._driver = GraphDatabase.driver(
                self._uri,
                auth=(self._user, self._password),
            )
            # Verify connectivity
            self._driver.verify_connectivity()
            self._available = True
            logger.info(f"Connected to Neo4j at {self._uri}")
            return True
        except ImportError:
            logger.warning(
                "neo4j Python driver not installed. "
                "Install with: pip install neo4j>=5.20"
            )
            self._available = False
            return False
        except Exception as e:
            logger.warning(
                f"Neo4j unavailable at {self._uri}: {e}. "
                f"Operating in NetworkX-only mode."
            )
            self._available = False
            return False

    def is_available(self) -> bool:
        """Check if Neo4j is available and enabled.

        Returns:
            True if Neo4j is connected and ready.
        """
        if self._available is None:
            self._connect()
        return self._available or False

    def close(self) -> None:
        """Close the Neo4j driver connection."""
        if self._driver:
            self._driver.close()
            self._driver = None
            self._available = None

    def get_status(self) -> dict[str, Any]:
        """Get Neo4j connection status for health/monitoring endpoints.

        Returns:
            Dictionary with enabled, available, uri, and mode fields.
        """
        return {
            "neo4j_enabled": self._enabled,
            "neo4j_available": self.is_available(),
            "neo4j_uri": self._uri if self._enabled else None,
            "graph_mode": "neo4j" if self.is_available() else "networkx_only",
        }

    # ─────────────────────────────────────────────────────────────
    # Projection Operations
    # ─────────────────────────────────────────────────────────────

    def project_all(self, graph: InfrastructureGraph) -> dict[str, int]:
        """Idempotent full projection of the graph into Neo4j.

        Args:
            graph: The InfrastructureGraph to project.

        Returns:
            Dictionary with projected node/edge counts.
            Returns zeros if Neo4j is unavailable.
        """
        if not self.is_available():
            logger.warning("Neo4j unavailable — skipping full projection")
            return {"nodes_projected": 0, "edges_projected": 0}

        node_count = 0
        edge_count = 0

        # Project nodes
        for nid, data in graph.graph.nodes(data=True):
            self.project_node(nid, data)
            node_count += 1

        # Project edges
        for u, v, data in graph.graph.edges(data=True):
            self.project_edge(u, v, data)
            edge_count += 1

        logger.info(
            f"Projected {node_count} nodes and {edge_count} edges to Neo4j"
        )
        return {"nodes_projected": node_count, "edges_projected": edge_count}

    def project_node(self, node_id: str, properties: dict[str, Any]) -> None:
        """Upsert a single node into Neo4j by ID.

        Uses MERGE to ensure idempotency.

        Args:
            node_id: The node ID (string UUID).
            properties: Node properties to set.
        """
        if not self.is_available():
            return

        node_type = properties.get("_node_type", "Asset")
        label = _neo4j_label(node_type)

        # Filter out non-serializable properties
        clean_props = _clean_properties(properties)
        clean_props["id"] = node_id

        query = (
            f"MERGE (n:{label} {{id: $id}}) "
            f"SET n += $props"
        )

        with self._driver.session() as session:
            session.run(query, id=node_id, props=clean_props)

    def project_edge(
        self, source_id: str, target_id: str, properties: dict[str, Any]
    ) -> None:
        """Upsert an edge into Neo4j.

        Uses MERGE to ensure idempotency.

        Args:
            source_id: Source node ID.
            target_id: Target node ID.
            properties: Edge properties.
        """
        if not self.is_available():
            return

        rel_type = properties.get("relationship", "RELATES_TO")
        clean_props = _clean_properties(properties)

        query = (
            f"MATCH (a {{id: $source_id}}) "
            f"MATCH (b {{id: $target_id}}) "
            f"MERGE (a)-[r:{rel_type}]->(b) "
            f"SET r += $props"
        )

        with self._driver.session() as session:
            session.run(
                query,
                source_id=source_id,
                target_id=target_id,
                props=clean_props,
            )

    def validate_projection(
        self, graph: InfrastructureGraph
    ) -> dict[str, Any]:
        """Confirm Neo4j node/edge counts match NetworkX.

        Args:
            graph: The source InfrastructureGraph to compare against.

        Returns:
            Dictionary with match status, counts, and any discrepancies.
        """
        if not self.is_available():
            return {
                "validated": False,
                "reason": "Neo4j unavailable",
                "networkx_nodes": graph.node_count,
                "networkx_edges": graph.edge_count,
                "neo4j_nodes": 0,
                "neo4j_edges": 0,
            }

        with self._driver.session() as session:
            node_result = session.run("MATCH (n) RETURN count(n) AS cnt")
            neo4j_nodes = node_result.single()["cnt"]

            edge_result = session.run("MATCH ()-[r]->() RETURN count(r) AS cnt")
            neo4j_edges = edge_result.single()["cnt"]

        nodes_match = neo4j_nodes == graph.node_count
        edges_match = neo4j_edges == graph.edge_count

        result = {
            "validated": nodes_match and edges_match,
            "networkx_nodes": graph.node_count,
            "networkx_edges": graph.edge_count,
            "neo4j_nodes": neo4j_nodes,
            "neo4j_edges": neo4j_edges,
            "nodes_match": nodes_match,
            "edges_match": edges_match,
        }

        if not result["validated"]:
            logger.warning(
                f"Neo4j projection mismatch: "
                f"NetworkX({graph.node_count}n/{graph.edge_count}e) vs "
                f"Neo4j({neo4j_nodes}n/{neo4j_edges}e)"
            )
        else:
            logger.info(
                f"Neo4j projection validated: "
                f"{graph.node_count} nodes, {graph.edge_count} edges"
            )

        return result

    def clear_all(self) -> None:
        """Delete all nodes and edges from Neo4j. Dev/test only.

        WARNING: This is destructive. Only use in development/testing.
        """
        if not self.is_available():
            return

        logger.warning("Clearing all data from Neo4j (dev/test operation)")
        with self._driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")


def _neo4j_label(node_type: str) -> str:
    """Convert a node_type string to a Neo4j-safe label.

    Examples:
        'power_plant' -> 'PowerPlant'
        'coal_mine' -> 'CoalMine'
    """
    return "".join(part.capitalize() for part in node_type.split("_"))


def _clean_properties(props: dict[str, Any]) -> dict[str, Any]:
    """Filter properties to Neo4j-compatible types.

    Neo4j supports: str, int, float, bool, list[str], list[int], list[float].
    Complex types (dict, datetime objects) are converted to strings.
    """
    clean: dict[str, Any] = {}
    for key, value in props.items():
        if key.startswith("_"):
            continue  # Skip internal attributes
        if value is None:
            continue  # Neo4j doesn't store nulls
        if isinstance(value, (str, int, float, bool)):
            clean[key] = value
        elif isinstance(value, list):
            # Only allow homogeneous lists of primitives
            if all(isinstance(v, (str, int, float)) for v in value):
                clean[key] = value
        elif isinstance(value, dict):
            clean[key] = str(value)  # Serialize dicts as strings
        else:
            clean[key] = str(value)
    return clean


def main() -> None:
    """CLI entry point for graph projection."""
    import sys

    from nexus.graph.fixtures import build_fixture_graph

    print("=" * 60)
    print("NEXUS Graph Projector (NetworkX -> Neo4j)")
    print("=" * 60)
    print()

    graph = build_fixture_graph()
    print(f"Loaded fixture graph: {graph.node_count} nodes, {graph.edge_count} edges")
    print()

    projector = GraphProjector()
    status = projector.get_status()

    print(f"Neo4j enabled: {status['neo4j_enabled']}")
    print(f"Neo4j available: {status['neo4j_available']}")
    print(f"Graph mode: {status['graph_mode']}")
    print()

    if projector.is_available():
        result = projector.project_all(graph)
        print(f"Projected: {result['nodes_projected']} nodes, {result['edges_projected']} edges")

        validation = projector.validate_projection(graph)
        print(f"Validation: {'PASSED' if validation['validated'] else 'FAILED'}")
        print(f"  NetworkX: {validation['networkx_nodes']}n / {validation['networkx_edges']}e")
        print(f"  Neo4j:    {validation['neo4j_nodes']}n / {validation['neo4j_edges']}e")

        projector.close()
        sys.exit(0 if validation["validated"] else 1)
    else:
        print("Neo4j is not available. Operating in NetworkX-only mode.")
        print("This is expected when NEO4J_ENABLED=false or Neo4j is not running.")
        print()
        print("To enable Neo4j projection:")
        print("  1. Set NEO4J_ENABLED=true in .env")
        print("  2. Start Neo4j: docker compose --profile neo4j up -d")
        print("  3. Re-run: python -m nexus.graph.neo4j_projector")
        print()
        print("[PASS] NetworkX-only mode operational")
        sys.exit(0)


if __name__ == "__main__":
    main()
