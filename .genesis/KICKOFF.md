# NEXUS — KICKOFF.md
## Paste-to-Resume Prompt (G6)

---

## Project Summary

NEXUS (Critical Infrastructure Resilience OS) is a decision-support system that ingests real-time and historical data across weather, coal supply, transport networks, and power infrastructure in India to predict cascading infrastructure disruptions 7–14 days ahead. It models propagation through a dependency graph of infrastructure assets, generates scenario comparisons, recommends evidence-backed interventions with quantified uncertainty, and cites every claim to a primary source. The system operates at Decision SUPPORT level — no autonomous action. Human approval is required before any recommendation is acted on. The architecture is graph-centric with layered ML (Approach C from PLAN.md brainstorm): a medallion data lake feeds PIT-correct features into an XGBoost baseline model, a FastAPI backend, and a Next.js dashboard. External APIs are unavailable → system falls back to fixture/demo mode transparently.

---

## Current Phase and Milestone

- **Phase**: Phase 1 — Baseline Risk Prediction (CPU-only, fixture data)
- **Current Milestone**: M1 — Repository Foundation and Domain Models
- **Status**: Genesis complete (G0–G6). No application code written yet. Starting M1.

---

## Last Verified State

Genesis ritual G0–G6 has been completed. The following are confirmed present:

- `.genesis/` spine: DONE.html, PLAN.md, LOOPS.md, context-graph.json, KICKOFF.md, implementation-notes.html
- `.genesis/decisions/`: 001 through 004 recorded
- `.genesis/checkpoints/CURRENT.md`: initialized
- `.genesis/wiki/`: index.md and all three concept pages
- Repo-root docs: AGENTS.md, PROJECT_SPEC.md, ARCHITECTURE.md, ROADMAP.md, DATA_CONTRACTS.md, MODEL_CARD.md, CONTRIBUTING.md, SECURITY.md
- Repo-root config: .env.example, .gitignore, docker-compose.yml, Makefile, pyproject.toml

**`make demo` has NOT been run yet** — Phase 1 application code has not been written. The first verifiable demo state will be after M1 completes and `python -m nexus.domain.models --validate` exits 0.

---

## Files Not to Touch in This Session (M1)

- All `.genesis/` files — genesis is sealed. Update CURRENT.md only.
- `DONE.html`, `PLAN.md`, `context-graph.json` — read-only until a phase gate is passed
- `docker-compose.yml` — do not modify until M8
- `apps/` — frontend and API code are off-limits until M6 and M7
- `models/` — ML training code is off-limits until M5
- `pipelines/` — ingestion code is off-limits until M2

**M1 freeze boundary**: `packages/domain/` only. One directory. Nothing else.

---

## Anti-Slop Rule

> **Run the demo command. Paste the exit code. Do not claim success without it.**

For M1: `python -m nexus.domain.models --validate`

The exit code must be `0`. If it is not `0`, enter the L2 DEBUG LOOP defined in LOOPS.md. Do not mark M1 complete until this command exits 0 in a clean environment.

---

## Loop Entry Point

1. Read `.genesis/checkpoints/CURRENT.md` — what is the active milestone?
2. Run the L5 HEALTH CHECK: `make lint && make typecheck && make test && make demo`
   - If this is before M1 completion, `make demo` will fail — that is expected. Run `make lint` only.
3. Run Gate 1: Did you read CURRENT.md? (must be Y before writing any code)
4. Implement only the files in the active milestone's freeze boundary.
5. Run the demo command. Paste exit code. Enter L4 VERIFY.
