"""NEXUS Infrastructure Graph Package.

Provides the infrastructure dependency graph layer for Phase 2.
Built on NetworkX with optional Neo4j projection.

Key components:
  - schema: Pydantic v2 node/edge models for the infrastructure graph
  - infrastructure: InfrastructureGraph class (NetworkX-backed)
  - validators: Graph validation rules and report generation
  - fixtures: Fixture graph data for demo/testing
  - cascade: Cascade propagation engine (M11)
"""

from nexus.graph.infrastructure import InfrastructureGraph
from nexus.graph.schema import (
    GraphNode,
    GraphEdge,
    RelationshipType,
    NodeType,
)

__all__ = [
    "InfrastructureGraph",
    "GraphNode",
    "GraphEdge",
    "RelationshipType",
    "NodeType",
]
