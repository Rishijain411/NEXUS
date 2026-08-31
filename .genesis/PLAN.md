# NEXUS — PLAN.md
## Architecture Brainstorm (G0.5) + Milestone Plan (G5)

---

## Brainstorm: Three Architectural Approaches

### Approach A — Monolithic ML Pipeline

**Name**: NEXUS-Mono

**Description**: A single end-to-end scikit-learn / XGBoost pipeline ingesting all data sources, training a unified tabular risk model, and serving predictions via a Flask app. All data preprocessing, feature engineering, model training, and inference live in one codebase with shared state.

**Strengths**:
- Fastest initial time-to-first-prediction; minimal infrastructure overhead
- Simple debugging — one stack trace, one log stream, one deployment unit

**Weaknesses**:
- Monolithic coupling means changing the feature engineering layer requires full retraining; no independent testability
- Cannot model cascading dependencies between infrastructure assets — graph relationships are flattened into tabular features, losing structural information

---

### Approach B — Event-Driven Streaming + Real-Time Risk Scoring

**Name**: NEXUS-Stream

**Description**: Apache Kafka ingests all data sources as event streams; Flink or Spark Streaming performs windowed feature computation; a stateful risk scoring service updates per-plant risk scores in real-time, publishing to a Redis pub/sub layer consumed by the frontend.

**Strengths**:
- Sub-minute latency from new data arrival to updated risk score — appropriate for rapidly evolving weather events
- Horizontal scaling; each source stream is independently consumable and replayable

**Weaknesses**:
- Massive infrastructure complexity upfront (Kafka, Flink, Redis, ZooKeeper) delays Phase 1 delivery by weeks and blocks CPU-only development
- Temporal correctness (point-in-time feature correctness, no leakage) is significantly harder to enforce in streaming joins than in batch pipelines

---

### Approach C — Modular Graph-Centric System with Layered ML

**Name**: NEXUS-Graph (Chosen)

**Description**: A medallion data lake (Bronze → Silver → Gold → FeatureStore) feeds a graph-structured representation of infrastructure dependencies (PostgreSQL+PostGIS in Phase 1, Neo4j in Phase 2). Layered ML models operate on point-in-time correct feature snapshots; an agent orchestrator with RAG evidence layer provides explainability; a FastAPI + Next.js stack serves the frontend.

**Strengths**:
- Graph representation directly models cascading propagation semantics — a coal supply disruption can trace through transport → plant stock → generation → grid deficit without feature engineering hacks
- Modular boundaries (domain models, feature engineering, ML, agent layer, API, frontend) allow independent testing, replacement, and incremental delivery without rewriting core logic

**Weaknesses**:
- More files and abstractions to maintain than the monolith; requires disciplined module boundaries
- Graph query performance at scale requires indexing strategy and may require Neo4j migration in Phase 2 (planned, not a surprise)

---

## ✅ Chosen Architecture: Approach C — NEXUS-Graph

**Rationale**: "Graph-centric with layered ML allows Phase 1 to be CPU-only and fast to deliver, while graph and streaming layers are additive in later phases without rewriting the core. Modular boundaries make individual components testable and replaceable."

---

## Phase 1 Milestones (G5)

### M1 — Repository Foundation and Domain Models
**Goal**: Establish Python package structure, domain entity models (Plant, TransportSegment, WeatherObservation, CoalStock), and Pydantic schemas. All models must be serializable to/from JSON and pass validation.

**Demo Command**:
```bash
python -m nexus.domain.models --validate
```
**Expected Output**: `✓ All domain models validated. 0 errors.`

**Files Touched**: `packages/domain/`

**Completion Criteria**:
- All domain entities have Pydantic v2 models with field validators
- `mypy` passes on `packages/domain/`
- Unit tests exist for each entity covering valid and invalid inputs
- No DB connection required — models are pure Python

---

### M2 — Data Contracts and Fixture Ingestion
**Goal**: Define machine-readable data contracts for all external sources. Implement fixture/demo data loaders that produce contract-conforming output. No live API calls yet.

**Demo Command**:
```bash
make ingest-fixtures && make validate-data
```
**Expected Output**: `✓ Fixture data ingested. Data quality report written to outputs/data_quality_report.json. 0 contract violations.`

**Files Touched**: `pipelines/ingestion/`, `DATA_CONTRACTS.md`

**Completion Criteria**:
- `DATA_CONTRACTS.md` has schema, cadence, and units for all 6 source types
- Fixture loaders exist for: weather, coal stock, transport events, satellite, power generation, grid demand
- Data quality report is machine-readable JSON (schema version, timestamp, per-source row counts, freshness flags)
- `INV-003`: fixture data response includes `"data_mode": "fixture"` field — never labeled as real

---

### M3 — Geospatial Processing Baseline
**Goal**: Load Indian infrastructure assets (power plants, substations, rail freight corridors) into PostgreSQL+PostGIS. Implement spatial queries: nearest weather station to plant, rail segments within flood extent, assets in risk zone.

**Demo Command**:
```bash
make test-geo
```
**Expected Output**: `pytest tests/geospatial/ — N passed, 0 failed, 0 skipped`

**Files Touched**: `packages/geospatial/`

**Completion Criteria**:
- PostgreSQL+PostGIS running via `docker-compose up`
- Seed migration loads ≥10 fixture plants with coordinates
- Spatial join test: given a flood polygon, returns correct list of assets within it
- All queries use parameterized statements (no SQL injection surface)

---

### M4 — Feature Engineering (PIT-Correct)
**Goal**: Implement point-in-time correct feature extraction from the Gold layer. Features are computed as of a specific `as_of` timestamp — no future data may appear.

**Demo Command**:
```bash
make features && python -c "from packages.features import check_no_leakage; check_no_leakage()"
```
**Expected Output**: `✓ Leakage check passed. No future observations in training window.`

**Files Touched**: `packages/features/`

**Completion Criteria**:
- Feature extraction function signature: `extract_features(as_of: datetime, plant_ids: list[str]) -> pd.DataFrame`
- Leakage test: call `extract_features(as_of=T)` and assert no row has `observation_timestamp > T`
- Feature catalog documents every feature: name, computation, source field, lookback window
- `mypy` and `ruff` pass on `packages/features/`

---

### M5 — Baseline ML + MLflow Tracking
**Goal**: Train a baseline XGBoost risk classifier on fixture feature data. All runs are logged to MLflow. Time-based train/val/test split is mandatory — random splits are a CI failure.

**Demo Command**:
```bash
make train && mlflow ui  # verify run appears at localhost:5000
```
**Expected Output**: MLflow run logged with metrics: `val_auc`, `test_auc`, `train_end_date`, `val_start_date`, `test_start_date`. No future dates in training window.

**Files Touched**: `models/training/`, `models/evaluation/`

**Completion Criteria**:
- Training script accepts `--train-end`, `--val-start`, `--val-end`, `--test-start` as CLI args
- `MODEL_CARD.md` updated with actual logged metrics — no placeholder values
- Leakage test passes on the exact training split used in the run
- `make lint` passes on all model code

---

### M6 — FastAPI Inference Endpoints
**Goal**: Serve risk predictions via a REST API. Endpoints return structured JSON with prediction intervals and data mode flag. No hallucinated responses.

**Demo Command**:
```bash
make api && curl localhost:8000/api/v1/risk/top
```
**Expected Output**: JSON array of top-N at-risk plants with `plant_id`, `risk_probability`, `lower_ci`, `upper_ci`, `lead_time_days`, `as_of`, `data_mode`.

**Files Touched**: `apps/api/`

**Completion Criteria**:
- `/health` endpoint returns `{"status": "ok", "data_mode": "fixture|live"}`
- `/api/v1/risk/top` returns top-10 plants by risk probability with CIs
- `/api/v1/risk/{plant_id}` returns per-plant risk detail with evidence links
- All endpoints have OpenAPI schema and pass `pytest tests/api/`
- `INV-003` enforced: fixture mode is labeled in every response

---

### M7 — Next.js Risk Dashboard
**Goal**: Build the frontend risk map — a map of India with plant markers colored by risk level, a sidebar with top-risk plants, and a detail panel. Must work against fixture API.

**Demo Command**:
```bash
make web  # risk map renders with plant markers at localhost:3000
```
**Expected Output**: Browser opens to map with ≥5 plant markers. Clicking a marker shows risk probability, CI bar, lead time, and data mode badge.

**Files Touched**: `apps/web/`

**Completion Criteria**:
- Map renders without console errors
- Plant markers are color-coded: green (<30%), amber (30–70%), red (>70%)
- Fixture mode shows a visible `[DEMO DATA]` banner
- Responsive layout works at 1280px and 1920px width
- No hardcoded API keys or secrets in frontend code

---

### M8 — Full Demo and CI
**Goal**: `make demo` runs the entire stack from a clean clone. GitHub Actions CI runs lint, typecheck, test, and demo on every PR. All Phase 1 gates pass.

**Demo Command**:
```bash
make demo  # entire stack from clean clone — exit code 0
```
**Expected Output**: Services start, fixture data ingested, API healthy, frontend accessible. All 4 Phase 1 gates verified in CI output.

**Files Touched**: `docker-compose.yml`, `.github/`, `Makefile`

**Completion Criteria**:
- `docker-compose up` brings up PostgreSQL+PostGIS, API, frontend
- `make demo` script: starts services → ingest fixtures → validate data → run tests → call API → exit 0
- CI workflow: `make lint && make typecheck && make test && make demo` all pass
- All Phase 1 DONE.html gates checked off with evidence

---

*End of PLAN.md*
