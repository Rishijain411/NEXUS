# Decision 002 — PostgreSQL + PostGIS as Primary Store

**Date**: 2026-08-31
**Status**: ACCEPTED
**Deciders**: Architecture agent (genesis)

## Context

NEXUS requires a database that can: (1) store infrastructure asset registries with geographic coordinates, (2) perform spatial queries (nearest station, assets within flood polygon, rail segments intersecting risk zone), and (3) serve as the topology source for the dependency graph. Options evaluated: PostgreSQL+PostGIS, MongoDB with geospatial indexes, Neo4j (graph-native), SQLite+SpatiaLite.

## Decision

**PostgreSQL 16 + PostGIS 3.4 as the primary operational store for Phase 1.** Neo4j is deferred to Phase 2 for the cascade propagation graph.

## Rationale

1. **Spatial maturity**: PostGIS is the gold standard for geospatial SQL. Supports ST_Within, ST_DWithin, ST_Intersects, and raster operations needed for satellite data overlays.
2. **ACID compliance**: Infrastructure asset data (plant registry, coal stock records) requires transactional consistency. No eventual-consistency surprises.
3. **Ecosystem**: Psycopg3, SQLAlchemy, Alembic, and GeoAlchemy2 provide a mature Python stack. No custom drivers.
4. **Docker-ready**: `postgis/postgis:16-3.4` official image — one line in docker-compose.yml.
5. **Phase 2 migration path**: Infrastructure topology can be exported from PostGIS and loaded into Neo4j for graph traversal without changing the source-of-truth schema.

## Consequences

- All geospatial data must be stored in EPSG:4326 (WGS84) with source CRS recorded as a separate field.
- Migrations are managed by Alembic. No raw schema changes allowed outside migration files.
- Read replicas are not configured in Phase 1 — single-writer, single-reader acceptable for demo scale.
- Neo4j introduced in Phase 2 operates as a **derived read model** — PostgreSQL remains the source of truth for topology.

## Alternatives Rejected

- **MongoDB geospatial**: Rejected — eventual consistency, weaker transactional guarantees, no PostGIS-equivalent spatial analysis functions.
- **Neo4j from Phase 1**: Rejected — graph database overhead not justified until cascade propagation (Phase 2). Adds complexity before baseline is working (FM-05).
- **SQLite+SpatiaLite**: Rejected — no concurrent write support, not suitable for multi-container deployment.
