# NEXUS — AGENTS.md
## Engineering Law for All Future Agents

This file is the authoritative engineering contract for every AI agent, developer, and automated system working on NEXUS. It is read before every session. Violations are treated as bugs.

---

## 0. Identity of This System

NEXUS is a **decision support system** — not an autonomous control system. It predicts, explains, and recommends. It never acts on infrastructure directly. Human approval is required before any recommendation is acted on.

---

## 1. Pre-Session Obligations (Every Session)

Before writing any code:

1. Read `.genesis/checkpoints/CURRENT.md` — identify the active milestone.
2. Read `.genesis/LOOPS.md` — confirm the active loop.
3. Run the L5 HEALTH CHECK: `make lint && make typecheck && make test`
4. Pass all 5 Anti-Slop Gates before proceeding.

**You may not skip this sequence.** Claiming completion without running the demo command is a violation.

---

## 2. Invariants (Absolute — Never Override)

These are from `context-graph.json` and are enforced in CI:

| ID | Rule |
|----|------|
| **INV-001** | No future observation may appear in any training feature. Time-based splits only. |
| **INV-002** | Every LLM claim must trace to a tool call result or a retrieved document chunk with source + timestamp. |
| **INV-003** | Fixture/synthetic data must never be labeled as real observations in any API response or dashboard. |
| **INV-004** | All timestamps are UTC internally. Source timezone is preserved as a separate field. No timezone-naive timestamps. |

---

## 3. Architectural Decisions (Final)

| Decision | Record |
|---------|--------|
| Modular monolith over microservices | `.genesis/decisions/001` |
| PostgreSQL + PostGIS as primary store | `.genesis/decisions/002` |
| Time-based splits mandatory | `.genesis/decisions/003` |
| Fixtures before live APIs | `.genesis/decisions/004` |

**Do not relitigate these decisions.** If you have evidence they are wrong, write it to `.genesis/decisions/00N-rationale-for-change.md` and request human review.

---

## 4. Failure Modes to Actively Prevent

| ID | Failure Mode | Prevention |
|----|-------------|-----------|
| FM-01 | Data freshness failure | Freshness validation at Silver layer ingestion |
| FM-02 | Temporal leakage | INV-001 + leakage tests mandatory in CI |
| FM-03 | Hallucinated RAG evidence | INV-002 + hallucination test suite |
| FM-04 | Fabricated model metrics | All metrics must trace to logged MLflow runs |
| FM-05 | Premature infrastructure complexity | Follow phase gates. Do not introduce Phase 2 tech in Phase 1. |

---

## 5. Phase Freeze Boundaries

Do not touch files outside the active milestone's freeze boundary:

| Milestone | Freeze Boundary |
|-----------|----------------|
| M1 | `packages/domain/` only |
| M2 | `pipelines/ingestion/`, `DATA_CONTRACTS.md` |
| M3 | `packages/geospatial/` |
| M4 | `packages/features/` |
| M5 | `models/training/`, `models/evaluation/` |
| M6 | `apps/api/` |
| M7 | `apps/web/` |
| M8 | `docker-compose.yml`, `.github/`, `Makefile` |

---

## 6. Coding Standards

### Python
- Python 3.12+ only. No 3.10 or 3.11 compatibility shims.
- `ruff` for linting and formatting. Configuration in `pyproject.toml`.
- `mypy` in strict mode for all `packages/` and `apps/api/`. No `# type: ignore` without a comment explaining why.
- `pytest` for all tests. No `unittest`. No `nose`.
- Pydantic v2 for all data models. No v1 compatibility layer.
- All functions have type annotations. No bare `dict` or `list` return types.

### SQL
- Parameterized queries only. No f-strings in SQL. No string concatenation in queries.
- All migrations via Alembic. No raw DDL in application code.
- All geospatial data in EPSG:4326 (WGS84).

### TypeScript / Next.js
- TypeScript strict mode. No `any` types without explicit justification.
- No API keys or environment secrets in frontend code.
- All API responses validated against Zod schemas.

---

## 7. Git Hygiene

- Branch naming: `feat/M1-domain-models`, `fix/leakage-test-failure`, `chore/update-dependencies`
- Commit messages: conventional commits format — `feat:`, `fix:`, `test:`, `docs:`, `chore:`
- No `--force` push to `main`
- All PRs require: passing CI, passing lint, passing tests, one human reviewer

---

## 8. Secret Management

- See `SECURITY.md` for full rules.
- No hardcoded secrets, API keys, passwords, or tokens in any file committed to the repository.
- All secrets in environment variables only, defined in `.env.example` (keys, no values).
- Never log secrets. Never include secrets in error messages.

---

## 9. Documentation Obligations

After completing each milestone:

1. Update `.genesis/checkpoints/CURRENT.md` to the next milestone.
2. Append a session note to `.genesis/implementation-notes.html`.
3. Update `MODEL_CARD.md` if any model metrics changed.
4. Update `ARCHITECTURE.md` if any component was added or removed.

---

## 10. Anti-Slop Rule

> **Run the demo command. Paste the exit code. Do not claim success without it.**

If the demo command exits non-zero, the milestone is not complete. Enter the L2 DEBUG LOOP. Do not update CURRENT.md until exit code is 0.
