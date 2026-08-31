"""NEXUS Infrastructure Graph Validators.

Validation rules for the infrastructure dependency graph.
Ensures structural integrity, prevents impossible relationships,
and flags data quality issues.

Validation severity levels:
  CRITICAL — Must be resolved before graph is usable
  WARNING  — Should be investigated but non-blocking
  INFO     — Informational finding
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from nexus.graph.infrastructure import InfrastructureGraph
from nexus.graph.schema import NodeType, RelationshipType

logger = logging.getLogger(__name__)


class ValidationSeverity(str, Enum):
    """Severity levels for graph validation findings."""

    CRITICAL = "CRITICAL"
    WARNING = "WARNING"
    INFO = "INFO"


class ValidationFinding(BaseModel):
    """A single validation finding."""

    severity: ValidationSeverity
    rule: str = Field(description="Name of the validation rule")
    message: str = Field(description="Human-readable description")
    node_id: str | None = Field(default=None, description="Affected node ID")
    edge_source: str | None = Field(default=None)
    edge_target: str | None = Field(default=None)


class ValidationReport(BaseModel):
    """Complete graph validation report."""

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc),
    )
    graph_node_count: int
    graph_edge_count: int
    findings: list[ValidationFinding] = Field(default_factory=list)
    critical_count: int = 0
    warning_count: int = 0
    info_count: int = 0
    passed: bool = Field(
        default=True,
        description="True if zero CRITICAL findings",
    )

    def add(self, finding: ValidationFinding) -> None:
        """Add a finding and update counts."""
        self.findings.append(finding)
        if finding.severity == ValidationSeverity.CRITICAL:
            self.critical_count += 1
            self.passed = False
        elif finding.severity == ValidationSeverity.WARNING:
            self.warning_count += 1
        else:
            self.info_count += 1


# ─────────────────────────────────────────────────────────────────
# Validation Rules
# ─────────────────────────────────────────────────────────────────

# Edges that are NOT allowed (semantically impossible)
IMPOSSIBLE_EDGES: set[tuple[str, str, str]] = {
    # A mine cannot DEPENDS_ON a grid region
    (NodeType.COAL_MINE.value, RelationshipType.DEPENDS_ON.value, NodeType.GRID_REGION.value),
    # A load center cannot SUPPLIES anything
    (NodeType.LOAD_CENTER.value, RelationshipType.SUPPLIES.value, NodeType.POWER_PLANT.value),
    (NodeType.LOAD_CENTER.value, RelationshipType.SUPPLIES.value, NodeType.COAL_MINE.value),
    # A grid region cannot SUPPLIES a mine
    (NodeType.GRID_REGION.value, RelationshipType.SUPPLIES.value, NodeType.COAL_MINE.value),
    # A power plant cannot SUPPLIES a mine
    (NodeType.POWER_PLANT.value, RelationshipType.SUPPLIES.value, NodeType.COAL_MINE.value),
}


def validate_no_orphan_plants(
    graph: InfrastructureGraph, report: ValidationReport
) -> None:
    """Every power plant must have at least one supplier.

    A plant with no incoming SUPPLIES or TRANSPORTS_VIA edge
    has no coal supply chain in the graph.
    """
    plants = graph.get_nodes_by_type(NodeType.POWER_PLANT)
    for plant in plants:
        plant_id = plant["id"]
        predecessors = list(graph.graph.predecessors(plant_id))

        has_supply = False
        for pred in predecessors:
            if graph.graph.has_edge(pred, plant_id):
                edge_data = graph.graph.edges[pred, plant_id]
                rel = edge_data.get("relationship", "")
                if rel in (
                    RelationshipType.SUPPLIES.value,
                    RelationshipType.TRANSPORTS_VIA.value,
                ):
                    has_supply = True
                    break

        if not has_supply:
            report.add(ValidationFinding(
                severity=ValidationSeverity.CRITICAL,
                rule="no_orphan_plants",
                message=(
                    f"Power plant '{plant.get('name', plant_id)}' has no "
                    f"incoming SUPPLIES or TRANSPORTS_VIA edge. "
                    f"It has no coal supply chain in the graph."
                ),
                node_id=plant_id,
            ))


def validate_no_impossible_edges(
    graph: InfrastructureGraph, report: ValidationReport
) -> None:
    """No semantically impossible edges should exist.

    For example, a mine cannot DEPENDS_ON a grid region.
    """
    for u, v, data in graph.graph.edges(data=True):
        rel = data.get("relationship", "")
        u_data = graph.graph.nodes.get(u, {})
        v_data = graph.graph.nodes.get(v, {})
        u_type = u_data.get("_node_type", "unknown")
        v_type = v_data.get("_node_type", "unknown")

        if (u_type, rel, v_type) in IMPOSSIBLE_EDGES:
            report.add(ValidationFinding(
                severity=ValidationSeverity.CRITICAL,
                rule="no_impossible_edges",
                message=(
                    f"Impossible edge: {u_type} --[{rel}]--> {v_type} "
                    f"between '{u_data.get('name', u)}' and '{v_data.get('name', v)}'"
                ),
                edge_source=u,
                edge_target=v,
            ))


def validate_no_disconnected_critical_assets(
    graph: InfrastructureGraph, report: ValidationReport
) -> None:
    """Critical assets (plants, mines) must not be completely disconnected.

    A critical asset is disconnected if it has zero edges (in + out).
    """
    critical_types = {NodeType.POWER_PLANT.value, NodeType.COAL_MINE.value}

    for nid, data in graph.graph.nodes(data=True):
        node_type = data.get("_node_type", "")
        if node_type not in critical_types:
            continue

        in_degree = graph.graph.in_degree(nid)
        out_degree = graph.graph.out_degree(nid)
        if in_degree == 0 and out_degree == 0:
            report.add(ValidationFinding(
                severity=ValidationSeverity.CRITICAL,
                rule="no_disconnected_critical_assets",
                message=(
                    f"Critical asset '{data.get('name', nid)}' ({node_type}) "
                    f"is completely disconnected (0 edges)."
                ),
                node_id=nid,
            ))


def validate_geometries(
    graph: InfrastructureGraph, report: ValidationReport
) -> None:
    """All nodes with geometry should have valid coordinates.

    Valid = latitude in [-90, 90], longitude in [-180, 180].
    For Indian infrastructure, we also warn if outside India bounds.
    """
    for nid, data in graph.graph.nodes(data=True):
        lat = data.get("latitude")
        lon = data.get("longitude")

        if lat is None and lon is None:
            # No geometry — skip (may be acceptable for some types)
            continue

        if lat is not None and (lat < -90 or lat > 90):
            report.add(ValidationFinding(
                severity=ValidationSeverity.CRITICAL,
                rule="valid_geometries",
                message=(
                    f"Node '{data.get('name', nid)}' has invalid "
                    f"latitude: {lat}"
                ),
                node_id=nid,
            ))

        if lon is not None and (lon < -180 or lon > 180):
            report.add(ValidationFinding(
                severity=ValidationSeverity.CRITICAL,
                rule="valid_geometries",
                message=(
                    f"Node '{data.get('name', nid)}' has invalid "
                    f"longitude: {lon}"
                ),
                node_id=nid,
            ))

        # India bounds check (warning only)
        if lat is not None and lon is not None:
            if not (6.0 <= lat <= 38.0 and 67.0 <= lon <= 98.0):
                report.add(ValidationFinding(
                    severity=ValidationSeverity.WARNING,
                    rule="india_bounds",
                    message=(
                        f"Node '{data.get('name', nid)}' coordinates "
                        f"({lat}, {lon}) are outside India's bounds. "
                        f"May be intentional for near-border assets."
                    ),
                    node_id=nid,
                ))


def validate_no_duplicate_edges(
    graph: InfrastructureGraph, report: ValidationReport
) -> None:
    """No two edges of the same type between the same pair of nodes.

    NetworkX DiGraph allows only one edge per (u, v) pair, so this
    primarily checks for edges that may have been overwritten.
    """
    edge_registry: dict[tuple[str, str, str], int] = {}
    for u, v, data in graph.graph.edges(data=True):
        rel = data.get("relationship", "unknown")
        key = (u, v, rel)
        edge_registry[key] = edge_registry.get(key, 0) + 1

    for (u, v, rel), count in edge_registry.items():
        if count > 1:
            report.add(ValidationFinding(
                severity=ValidationSeverity.WARNING,
                rule="no_duplicate_edges",
                message=(
                    f"Duplicate edge: {u} --[{rel}]--> {v} "
                    f"appears {count} times."
                ),
                edge_source=u,
                edge_target=v,
            ))


def validate_self_loops(
    graph: InfrastructureGraph, report: ValidationReport
) -> None:
    """No node should have an edge to itself."""
    for u, v, data in graph.graph.edges(data=True):
        if u == v:
            report.add(ValidationFinding(
                severity=ValidationSeverity.CRITICAL,
                rule="no_self_loops",
                message=(
                    f"Self-loop detected on node '{u}' "
                    f"with relationship '{data.get('relationship', 'unknown')}'"
                ),
                node_id=u,
            ))


def validate_graph(graph: InfrastructureGraph) -> ValidationReport:
    """Run all validation rules against the graph.

    Args:
        graph: The InfrastructureGraph to validate.

    Returns:
        A ValidationReport with all findings.
    """
    report = ValidationReport(
        graph_node_count=graph.node_count,
        graph_edge_count=graph.edge_count,
    )

    # Run all validation rules
    validate_no_orphan_plants(graph, report)
    validate_no_impossible_edges(graph, report)
    validate_no_disconnected_critical_assets(graph, report)
    validate_geometries(graph, report)
    validate_no_duplicate_edges(graph, report)
    validate_self_loops(graph, report)

    # Summary info
    summary = graph.summary()
    report.add(ValidationFinding(
        severity=ValidationSeverity.INFO,
        rule="graph_summary",
        message=(
            f"Graph contains {summary['total_nodes']} nodes "
            f"({summary['node_types']}) and {summary['total_edges']} edges "
            f"({summary['edge_types']})"
        ),
    ))

    return report
