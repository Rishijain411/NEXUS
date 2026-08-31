# ADR-007: react-force-graph-2d for Infrastructure Graph Visualization

## Status: ACCEPTED

## Date: 2026-08-31

## Context

Phase 2 (M15) adds an `/infrastructure` page to visualize the infrastructure
dependency graph. Options considered: d3-force (raw), react-force-graph-2d,
cytoscape.js, vis-network.

## Decision

- **react-force-graph-2d** is the visualization library for `/infrastructure`.
- The backend graph representation (NetworkX) is **independent** of the visualization.
- The API returns graph data in a generic `{nodes: [...], links: [...]}` format.
- No domain/business logic is coupled to react-force-graph.

### Required UX capabilities:
- Zoom and pan
- Node selection with detail panel
- Upstream/downstream dependency highlighting on selection
- Visual distinction of node types (color-coded) and relationship types (line styles)
- Loading, empty-state, and error-state handling
- Performance-safe for the fixture graph size (~50 nodes, ~80 edges)

## Consequences

- The visualization library can be swapped without changing backend code.
- Graph data format follows a generic convention, not react-force-graph-specific.
- No additional graph database introduced in the frontend.
