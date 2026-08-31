# ADR-005: Neo4j as Optional Graph Projection with Graceful Fallback

## Status: ACCEPTED

## Date: 2026-08-31

## Context

Phase 2 introduces an infrastructure dependency graph (M9–M10). The graph is built
in NetworkX first and optionally projected to Neo4j for read-optimized traversal.
Neo4j may not always be available (CI, local dev without Docker, production outages).

## Decision

- **NetworkX is the functional graph baseline.** All graph queries, cascade propagation,
  and scenario simulation use NetworkX directly.
- **PostgreSQL remains the authoritative relational store.** No business logic moves to Cypher.
- **Neo4j is a read-optimized projection only.** When available, the full graph is
  projected via idempotent MERGE operations.
- **NEO4J_ENABLED=true/false** environment variable controls projection behavior.
- **Neo4j is an optional Docker Compose profile**, not a hard dependency.
- **Neo4j unavailability is logged as a warning**, not silently swallowed.
- **System health endpoint exposes Neo4j availability status.**
- **Tests cover both Neo4j-available and Neo4j-unavailable code paths.**

## Consequences

- NEXUS operates fully without Neo4j (NetworkX-only mode).
- When Neo4j is available, graph traversal queries can use either backend.
- No Cypher contains business logic — all rules live in Python.
- Docker Compose uses `profiles: ["neo4j"]` to make Neo4j opt-in.
