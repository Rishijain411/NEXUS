# NEXUS Wiki — Index

This wiki documents domain concepts, architectural patterns, and engineering decisions for NEXUS. All concept pages are authoritative references — link to them from code comments and PR descriptions.

---

## Concept Pages

### [concepts/temporal-leakage.md](concepts/temporal-leakage.md)
**Temporal leakage** — the most dangerous failure mode in infrastructure risk ML. Occurs when future observations appear in training features. Covers: definition, detection test, chronological split requirement, leakage test pattern. **Read this before writing any ML code.**

### [concepts/cascading-risk.md](concepts/cascading-risk.md)
**Cascading risk propagation** — how a disruption at one infrastructure node propagates through dependency edges to affect downstream assets. Covers graph propagation semantics, the distinction between correlation and causation in risk scoring, and the difference between impact graphs and causal graphs. **Read this before touching the scenario engine.**

### [concepts/point-in-time-features.md](concepts/point-in-time-features.md)
**Point-in-time (PIT) correct features** — what it means for a feature value to be valid as of a specific timestamp. Covers the PIT correctness definition, how Feast enforces it via entity snapshots, and why naive SQL joins (JOIN ON date) silently leak future data. **Read this before writing any feature extraction code.**

---

## Log

See [log.md](log.md) for research findings from the L3 RESEARCH LOOP — linked to official documentation and dated.

---

## Decision Records

All architectural decisions are in `.genesis/decisions/`. The wiki does not duplicate them — link to them.

| ID | Decision |
|----|----------|
| 001 | Modular monolith over microservices |
| 002 | PostgreSQL + PostGIS as primary store |
| 003 | Time-based splits mandatory |
| 004 | Fixtures before live APIs |
