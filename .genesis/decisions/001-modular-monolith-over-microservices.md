# Decision 001 — Modular Monolith Over Microservices

**Date**: 2026-08-31
**Status**: ACCEPTED
**Deciders**: Architecture agent (genesis)

## Context

NEXUS has five distinct functional concerns: data ingestion, feature engineering, ML training/inference, agent reasoning, and presentation. These could be separated into independent microservices (each with its own repo, deployment, and network boundary) or kept as a modular monolith (one repo, one deployment unit, clear internal module boundaries).

## Decision

**Adopt a modular monolith for Phase 1–2.** Services will be organized as Python packages (`packages/domain`, `packages/features`, `packages/geospatial`) and applications (`apps/api`, `apps/web`) within a single repository with clear import boundaries. No inter-service network calls. No service mesh.

## Rationale

1. **Delivery speed**: Microservices require container orchestration, service discovery, and inter-service auth from day one. A modular monolith delivers Phase 1 in weeks, not months.
2. **Testability**: All components can be tested in a single pytest run without mocking network calls. Integration tests are trivial.
3. **Refactoring safety**: Module boundaries enforce the same separation of concerns as microservices, but boundaries can be adjusted without redeployment.
4. **Failure tolerance**: Fewer moving parts = fewer failure modes. INV-003 (fixture mode) is trivially implemented without distributed config.
5. **Future-proof**: If Phase 3+ requires independent scaling of the inference service, the module boundary is the extraction point. No rewrite required.

## Consequences

- All packages share one Python virtual environment. Dependency conflicts must be resolved centrally.
- Import cycles between packages are forbidden (enforced by `import-linter` in CI).
- If team size exceeds 10 engineers, revisit microservices extraction for high-throughput components (ML inference, data pipeline).

## Alternatives Rejected

- **Full microservices from day one**: Rejected — FM-05 (premature infrastructure complexity). Blocked Phase 1 delivery by 4–6 weeks with no benefit at current team size.
- **Serverless functions**: Rejected — cold start latency incompatible with real-time risk scoring requirements. No persistent state.
