# NEXUS — ARCHITECTURE.md
## System Component Diagram and Data Flow

---

## Chosen Architecture: Approach C — Modular Graph-Centric with Layered ML

See `.genesis/PLAN.md` for brainstorm rationale and `.genesis/decisions/` for individual decision records.

---

## High-Level Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         LAYER 1: DATA SOURCES                        │
│                                                                       │
│  WeatherSource  SatelliteSource  TransportSource  PowerPlantSource   │
│  GovernmentSource               NewsSource        (coal, CEA, POSOCO)│
└────────────────────────────┬────────────────────────────────────────┘
                             │ raw ingest (Parquet, immutable)
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     LAYER 2: STORAGE (Medallion Lake)                │
│                                                                       │
│  Bronze Layer (raw, immutable) → Silver Layer (validated, UTC)       │
│  → Gold Layer (enriched, joined) → Feature Store (PIT-correct)       │
│                                                                       │
│  PostgreSQL + PostGIS (infrastructure asset registry, topology)       │
│  DuckDB (analytical queries, feature store backing — Phase 1)         │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      LAYER 3: COMPUTE                                 │
│                                                                       │
│  DataPipeline → FeatureEngineering → MLTraining → MLInference        │
│  ScenarioEngine (Phase 2)    OptimizationEngine (Phase 4)            │
└──────────────────────┬──────────────────────┬───────────────────────┘
                       │                      │
                       ▼                      ▼
┌────────────────────────────┐   ┌────────────────────────────────────┐
│      LAYER 4: AI           │   │     LAYER 5: PRESENTATION           │
│                            │   │                                      │
│  RAGIndex                  │   │  FastAPI Backend                     │
│  EvidenceLayer             │   │  ├── /health                         │
│  ToolLayer                 │   │  ├── /api/v1/risk/top                │
│  AgentOrchestrator         │   │  ├── /api/v1/risk/{plant_id}         │
│  (Phase 3+)                │   │  └── /api/v1/scenarios              │
└────────────────────────────┘   │                                      │
           │                     │  Next.js Frontend                    │
           └────────────────────►│  ├── Risk Map (plant markers)        │
                                 │  ├── Cascade Visualization           │
                                 │  ├── Scenario Comparison Table       │
                                 │  └── Evidence Citation Panel         │
                                 └────────────────────────────────────┘
```

---

## Data Flow (Detailed)

### Ingestion Flow (Bronze → Gold)
```
External Source
    │
    │  [raw ingest — schema-native, immutable]
    ▼
Bronze Layer (Parquet, partitioned by source + ingestion_date)
    │
    │  [validate schema, convert timestamps to UTC,
    │   record source_timezone, deduplicate, flag quality]
    ▼
Silver Layer (schema-normalized, UTC timestamps, quality flags)
    │
    │  [spatial join with PostGIS asset registry,
    │   cross-source enrichment, unit standardization]
    ▼
Gold Layer (domain-ready, spatially enriched)
    │
    │  [PIT-correct feature extraction — as_of_timestamp gated]
    ▼
Feature Store (entity_id × as_of_timestamp × feature_values)
```

### Training Flow
```
Feature Store
    │  [time-based split: train < val < test, all dates logged to MLflow]
    ▼
MLTraining (XGBoost Phase 1, ensemble Phase 3+)
    │  [logs: metrics, parameters, split dates, feature importances]
    ▼
MLflow Model Registry (champion model artifact)
    │
    ▼
MLInference (stateless, loads champion model)
    │  [returns: risk_probability, lower_ci, upper_ci, lead_time_days]
    ▼
FastAPI Backend → Next.js Frontend
```

### Agent Flow (Phase 3+)
```
User Query
    │
    ▼
AgentOrchestrator
    ├── ToolLayer.query_risk_score(plant_id, as_of) → JSON
    ├── ToolLayer.get_cascade_graph(disruption_id) → JSON
    ├── ToolLayer.run_scenario(params) → JSON
    └── RAGIndex.search(query) → chunks[source, date, content_hash]
                    │
                    ▼
              EvidenceLayer (validates that every claim has a source)
                    │
                    ▼
              Structured Response (claim + evidence_id + source + timestamp)
                    │
                    ▼
              FastAPI Backend → Frontend Evidence Panel
```

---

## Technology Stack

| Layer | Technology | Phase Introduced |
|-------|-----------|-----------------|
| Language | Python 3.12 | Phase 1 |
| Data models | Pydantic v2 | Phase 1 |
| Linting | ruff | Phase 1 |
| Type checking | mypy (strict) | Phase 1 |
| Testing | pytest | Phase 1 |
| Primary DB | PostgreSQL 16 + PostGIS 3.4 | Phase 1 |
| Analytics | DuckDB | Phase 1 |
| ML framework | XGBoost | Phase 1 |
| Experiment tracking | MLflow | Phase 1 |
| API framework | FastAPI | Phase 1 |
| Frontend | Next.js 14 (TypeScript) | Phase 1 |
| Containerization | Docker Compose | Phase 1 |
| Graph DB | Neo4j | Phase 2 |
| Orchestration | Prefect | Phase 2 |
| Vector store | Chroma / pgvector | Phase 3 |
| Agent framework | LangGraph | Phase 3 |
| Optimization | PuLP / OR-Tools | Phase 4 |

---

## Directory Structure (Target)

```
nexus/
├── packages/
│   ├── domain/          # M1 — Pydantic domain entities
│   ├── geospatial/      # M3 — PostGIS spatial queries
│   └── features/        # M4 — PIT-correct feature extraction
├── pipelines/
│   └── ingestion/       # M2 — Bronze/Silver/Gold ETL
├── models/
│   ├── training/        # M5 — XGBoost training scripts
│   └── evaluation/      # M5 — Leakage tests, metrics
├── apps/
│   ├── api/             # M6 — FastAPI backend
│   └── web/             # M7 — Next.js frontend
├── data/
│   └── fixtures/        # Fixture data (committed)
├── outputs/             # Generated outputs (gitignored except schema)
├── tests/               # Mirrors packages/ + apps/
└── .genesis/            # Genesis spine (sealed)
```

---

## Invariants (From context-graph.json)

All invariants are CI-blocking. See `context-graph.json` for enforcement details.

- **INV-001**: No temporal leakage in features or training
- **INV-002**: Every agent claim traces to a tool call or RAG chunk
- **INV-003**: Fixture data is always labeled as `data_mode: "fixture"`
- **INV-004**: All timestamps are UTC internally with source timezone preserved
