# ADR-006: PyPSA Simplified Model with Representative Subset

## Status: ACCEPTED

## Date: 2026-08-31

## Context

Phase 2 (M13) introduces PyPSA power-system modeling. The NEXUS fixture dataset
contains 30 thermal power plants. Modeling all 30 in PyPSA would imply validation
against actual Indian grid topology that we do not have.

## Decision

- **~10 representative plants across 3 grid regions** are selected for the PyPSA model.
- The full 30-plant dataset remains available to NEXUS for risk prediction.
- Plant/region selection is **documented with rationale** (geographic spread, capacity mix).
- The PyPSA network is **explicitly labeled as a simplified demonstration model**.
- Every simulation result includes:
  - `model_assumptions: list[str]` — always populated
  - `disclaimer: str` — always present: "Simplified model — not validated against
    actual Indian grid operator data."
- No claims of validation against NLDC/RLDC data.
- The implementation is **modular** — the representative network can be expanded later.

## Consequences

- Honest scope: we do not overstate what the model represents.
- MODEL_CARD.md documents the simplification.
- The PyPSA module has a clear expansion path for Phase 3+.
