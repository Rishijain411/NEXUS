# NEXUS — Checkpoint: CURRENT.md

## Active Milestone

**Phase 2 Complete — Moving to Phase 3 (LLM RAG & Agentic Resilience Operations)**

Phase: Phase 2 — Infrastructure Dependency Graph & Cascading Disruption OS (COMPLETE)

---

## Milestone Summary (Phase 2 Retrospective)

Phase 2 of NEXUS transforms the system from a per-plant risk estimator into a dependency-aware cascading disruption OS.
All components run deterministically with explicit assumption logging, graceful degradation, and full test coverage.

- **M9 (Infrastructure Graph Schema + NetworkX Layer)**: Complete Pydantic v2 graph schema (`nexus/graph/schema.py`), `InfrastructureGraph` class with NetworkX baseline (`nexus/graph/infrastructure.py`), graph validation rules (`nexus/graph/validators.py`), and 32-node fixture graph linking Indian Coal Mines → Rail Hubs → Power Plants → Grids → Load Centers. Validated with 0 critical errors (`python -m nexus.graph.validate --report`).
- **M10 (Neo4j Projection Pipeline with Graceful Fallback)**: Idempotent MERGE projection (`nexus/graph/neo4j_projector.py`) adhering to ADR-005. NetworkX remains functional baseline with graceful fallback when Neo4j is disabled or unavailable. Validated with exit code 0 (`python -m nexus.graph.neo4j_validate`).
- **M11 (Deterministic Cascade Propagation Engine)**: Physics-grounded cascade simulator (`nexus/graph/cascade.py`) modeling Supply Reduction → Inventory Depletion → Generation Curtailment → Grid Stress. Every single propagation step explicitly logs assumptions and supporting graph evidence. Verified with demo scenario (`python -m nexus.graph.cascade --demo-scenario`).
- **M12 (Scenario Engine & Extended REST API)**: Scenario builder (`nexus/simulation/scenario.py`) simulating multi-day disruption trajectories with per-plant inventory depletion curves, generation impact timelines, and economic impact estimations. Extended FastAPI backend (`apps/api/main.py`) with 7 new endpoints (`/scenarios`, `/cascades`, `/graph/topology`, `/graph/assets`, `/graph/dependencies`, `/simulation/power`).
- **M13 (PyPSA Simplified Power Network Simulation)**: Simplified 3-region (NR, ER, SR) DC merit-order power dispatch model (`nexus/simulation/power.py`) covering 10 representative thermal plants (~27.4 GW). Every run exposes explicit assumptions and mandatory disclaimer per ADR-006. Documented in `MODEL_CARD.md`.
- **M14 (Graph-Derived Features & Model v2 Comparison)**: 7 new graph-derived features (`supplier_count`, `alternative_route_count`, `upstream_disruption_count_7d`, `dependency_depth`, `single_point_failure_score`, `downstream_impact_mw`, `betweenness_centrality`) in `nexus/features/`. Retrained and logged Model v1 vs Model v2 in `models/training/train_v2.py`, verified with `python -m nexus.models.compare`.
- **M15 (Cascade Visualization in Next.js)**: Interactive Force-Directed Graph on `/infrastructure` with dynamic node selection, upstream/downstream dependency highlighting, search filtering, and node inspector; interactive Scenario Builder UI on `/scenarios` with disruption sliders, KPIs, inventory trajectories, and assumptions panel. Next.js production build verified.

---

## Milestone Execution Record (Phase 1 & Phase 2)

| Milestone | Scope | Demo / Test Command | Exit Code | Status | Date |
|-----------|-------|--------------------|-----------|--------|------|
| **M1** | Domain Models | `python -m nexus.domain --validate` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M2** | Ingestion & Contracts | `python -m pipelines.ingestion.ingest` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M3** | Geospatial Engine | `pytest tests/geospatial/ -v` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M4** | Feature Store & Leakage | `python -c "from nexus.features import check_no_leakage; check_no_leakage()"` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M5** | Baseline ML Training | `python -m models.training.train` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M6** | FastAPI Endpoints | `pytest tests/api/ -v` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M7** | Next.js Dashboard | `apps/web` (overview, map, dossier, metrics) | `0` | ✅ COMPLETE | 2026-08-31 |
| **M8** | Full Suite & CI | `pytest tests/ -v --no-header` (64/64 passed) | `0` | ✅ COMPLETE | 2026-08-31 |
| **M9** | Infrastructure Graph | `python -m nexus.graph.validate --report` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M10** | Neo4j Fallback Projection | `python -m nexus.graph.neo4j_validate` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M11** | Cascade Engine | `python -m nexus.graph.cascade --demo-scenario` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M12** | Scenario Simulation & API | `pytest tests/simulation/ tests/api/ -v` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M13** | PyPSA Power Model | `python -m nexus.simulation.power --demo` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M14** | Graph Features & ML v2 | `python -m nexus.models.compare` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M15** | Graph & Scenario Frontend | `npm run build` in `apps/web` (10/10 routes) | `0` | ✅ COMPLETE | 2026-08-31 |

---

## Phase 2 Anti-Slop Gate Status (Final)

- [x] **Gate 1**: Graph validation report shows 0 critical errors (`python -m nexus.graph.validate --report`)
- [x] **Gate 2**: Neo4j projection validates or operates in NetworkX-only fallback mode (exit code 0)
- [x] **Gate 3**: Cascade result lists explicit assumptions for every step (`python -m nexus.graph.cascade --demo-scenario`)
- [x] **Gate 4**: PyPSA output contains mandatory disclaimer string (`python -m nexus.simulation.power --demo`)
- [x] **Gate 5**: Model comparison report logged with metrics with vs without graph features (`python -m nexus.models.compare`)
- [x] **Gate 6**: Full test suite passes: 156/156 passed with zero failures (`pytest tests/`)
- [x] **Gate 7**: Scenario builder UI (`/scenarios`) and Force Graph UI (`/infrastructure`) build and render cleanly in browser

