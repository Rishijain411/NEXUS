# NEXUS — ROADMAP.md
## Four Phases with Explicit Completion Gates

---

## Phase 1 — Baseline Risk Prediction
**Theme**: CPU-only, fixture data, demonstrable end-to-end pipeline

**Duration estimate**: 3–4 weeks
**Architecture constraint**: No streaming, no graph DB, no agent layer. Get the basics right.

### Milestones
| ID | Name | Demo Command |
|----|------|-------------|
| M1 | Repository foundation and domain models | `python -m nexus.domain.models --validate` |
| M2 | Data contracts and fixture ingestion | `make ingest-fixtures && make validate-data` |
| M3 | Geospatial processing baseline | `make test-geo` |
| M4 | Feature engineering (PIT-correct) | `make features && python -c "from packages.features import check_no_leakage; check_no_leakage()"` |
| M5 | Baseline ML + MLflow tracking | `make train && mlflow ui` |
| M6 | FastAPI inference endpoints | `make api && curl localhost:8000/api/v1/risk/top` |
| M7 | Next.js risk dashboard | `make web` |
| M8 | Full demo and CI | `make demo` |

### Phase 1 Completion Gate
All items from `DONE.html` Section 2 — Phase 1 Gate must be checked off with evidence:
- `make demo` exits 0 from clean clone
- `pytest` passes, zero skipped
- Time-based splits enforced
- At least one leakage test passes
- No fabricated metrics in MODEL_CARD.md
- Data quality report is machine-readable JSON
- AGENTS.md updated with all architectural decisions

---

## Phase 2 — Cascading Risk Graph
**Theme**: Infrastructure dependency graph, cascade propagation, scenario engine

**Depends on**: Phase 1 gate passed and all Phase 1 tests green

**New components introduced**:
- Neo4j graph database (derived read model from PostgreSQL)
- Prefect orchestration for pipeline scheduling
- Cascade propagation engine (deterministic)
- Scenario comparison API
- Cascade visualization in frontend

### Phase 2 Completion Gate
- Infrastructure graph loads into Neo4j and passes schema validation
- Cascade propagation produces deterministic output for a given seed
- Scenario engine API returns structured JSON
- Cascade visualization renders in frontend
- All Phase 1 tests still pass (zero regression)

---

## Phase 3 — Agent Layer + RAG Evidence Chain
**Theme**: Explainability, evidence grounding, hallucination prevention

**Depends on**: Phase 2 gate passed

**New components introduced**:
- LangGraph agent orchestrator
- Vector store (Chroma or pgvector) for RAG index
- Evidence layer with content_hash validation
- Hallucination safeguard test suite
- Evidence citation panel in frontend

### Phase 3 Completion Gate
- Every agent claim traces to a tool call result or RAG chunk
- Hallucination safeguard suite passes (≥5 adversarial prompts)
- RAG chunks contain source, publication_date, content_hash
- Evidence coverage metric logged per agent run
- All Phase 1 and 2 tests still pass

---

## Phase 4 — Optimization + Human-in-the-Loop
**Theme**: Intervention recommendation, decision logging, reproducibility

**Depends on**: Phase 3 gate passed

**New components introduced**:
- Optimization engine (PuLP or OR-Tools)
- Human approval workflow (API + UI)
- Decision audit log
- Ablation study runner (`make ablation`)
- Full CI across all four phases

### Phase 4 Completion Gate
- Optimization formulation documented in prose (objective, constraints, solver)
- Ablation results reproducible via `make ablation`
- No fabricated benchmark results
- Human approval workflow works end-to-end
- All four phase test suites pass in GitHub Actions CI

---

## Technology Introduction Timeline

| Technology | Phase | Reason for Deferral |
|-----------|-------|-------------------|
| PostgreSQL + PostGIS | 1 | Core — needed from the start |
| DuckDB | 1 | Lightweight analytics, no server |
| XGBoost + MLflow | 1 | Baseline ML |
| FastAPI + Next.js | 1 | Core presentation |
| Neo4j | 2 | Graph queries only needed for cascade propagation |
| Prefect | 2 | Orchestration not needed until pipeline is proven |
| LangGraph + Chroma | 3 | Agent layer only after compute pipeline is stable |
| PuLP / OR-Tools | 4 | Optimization only after scenarios are working |
| Kafka / Flink | POST-4 | Streaming only if latency requirements emerge |

---

## Risks

| Risk | Probability | Mitigation |
|------|------------|-----------|
| Live API access delays | High | Fixtures before live APIs (Decision 004) |
| Temporal leakage in ML | Medium | INV-001 + mandatory leakage tests |
| FM-05: Premature complexity | Medium | Phase freeze boundaries enforced |
| Neo4j migration complexity | Low | PostgreSQL is source of truth; Neo4j is derived |
| Hallucination in agent layer | Medium | INV-002 + adversarial test suite (Phase 3) |
