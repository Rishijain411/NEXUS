# NEXUS — Checkpoint: CURRENT.md

## Active Milestone

**Phase 3 Complete — Moving to Phase 4 (Continuous Optimization & Production Deployment)**

Phase: Phase 3 — Evidence-Grounded AI Investigation Layer & Agent Architecture (COMPLETE)

---

## Milestone Summary (Phase 3 Retrospective)

Phase 3 introduces an evidence-grounded AI investigation layer answering *"Why did Plant X risk increase?"* backed by deterministic tools, cited regulatory guidelines, and mechanical hallucination safeguards.

- **M16 (Deterministic Tool Layer)**: 12 strictly-typed, read-only system tools (`nexus/agents/tools/`) returning uniform `ToolResult` envelopes with system-generated `tool_call_id`, UTC timestamps, and provenance tracking. Verified with `python -m nexus.agents.tools --test-all` (exit code 0).
- **M17 (RAG Document Ingestion & Retrieval)**: CPU-first sparse TF-IDF vector representation pipeline (`nexus/rag/`) with `EmbeddingProvider` abstraction per ADR-009, 512-word chunking, sentence preservation, SHA-256 deduplication, and zero GPU dependencies. Ingested public CEA, NDMA, Ministry of Coal documents + 5 synthetic demo SOPs (INV-003). Verified with `python -m nexus.rag.search --query "coal stock critical threshold"` (exit code 0).
- **M18 (Multi-Agent Architecture + Orchestrator)**: Logical agents (`MonitoringAgent`, `InvestigationAgent`, `ScenarioAgent`, `EvidenceAgent`, `RiskExplanationAgent`, `DecisionSynthesisAgent`) coordinated by `AgentOrchestrator` (`nexus/agents/`). Verified with `python -m nexus.agents.investigate --plant-id plant-0000 --question "Why did risk increase?"` (exit code 0).
- **M19 (Mechanical Hallucination Safeguards & Eval Suite)**: Hard verification layer (`nexus/agents/safeguards.py`) with `ClaimExtractor`, `CitationVerifier`, and `UnsupportedClaimFilter` enforcing INV-002 mechanically. Verified benchmark with `python -m nexus.agents.evaluate --full` achieving `unsupported_claim_rate = 0.0%` (< 0.05 gate requirement).
- **M20 (Investigation UI & Extended REST API)**: Interactive Investigation console (`apps/web/src/app/investigate/`) featuring risk delta before/after cards, telemetry tables, cited document drawer with similarity scores, atomic factual claims with evidence badges, and expandable tool traces. Extended FastAPI backend (`apps/api/main.py`) with 6 new endpoints under `/api/v1/agent/*`. Production Next.js build verified across 11 routes.

---

## Milestone Execution Record (All Phases)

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
| **M16** | Deterministic Tool Layer | `python -m nexus.agents.tools --test-all` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M17** | RAG Ingestion & Retrieval | `python -m nexus.rag.search --query "coal stock critical threshold"` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M18** | Multi-Agent Orchestrator | `python -m nexus.agents.investigate --plant-id plant-0000` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M19** | Mechanical Safeguards & Eval | `python -m nexus.agents.evaluate --full` | `0` | ✅ COMPLETE | 2026-08-31 |
| **M20** | Investigation UI & API | `npm run build` in `apps/web` (11/11 routes) | `0` | ✅ COMPLETE | 2026-08-31 |

---

## Phase 3 Anti-Slop Gate Status (Final)

- [x] **Gate 1**: Evaluation suite shows `unsupported_claim_rate < 0.05` (`0.0%` achieved via `python -m nexus.agents.evaluate --full`)
- [x] **Gate 2**: Agent refuses to invent data for unknown plants and explicitly states unavailability
- [x] **Gate 3**: Every factual statement produced links to a verified system-generated `tool_call_id` or `chunk_id` (INV-002)
- [x] **Gate 4**: Responses and document chunks derived from synthetic data are clearly labeled `[SYNTHETIC DEMO]` (INV-003)
- [x] **Gate 5**: Full regression test suite passes: 191/191 passed with zero regressions (`pytest tests/`)
- [x] **Gate 6**: Benchmark evaluation report logged with complete metrics (`outputs/agent_eval_report.json`)

