# NEXUS — PROJECT_SPEC.md
## Problem Statement, Scope, and Non-Goals

---

## Problem Statement

India's power sector is operationally fragile at the intersection of weather, coal logistics, and grid demand. A single monsoon event can simultaneously flood rail freight corridors, delay coal rakes to multiple thermal plants, and cause generation deficits in state grids — but the current information landscape is fragmented: weather agencies, coal ministries, railways, and grid operators maintain separate data systems with no integrated risk view.

**NEXUS addresses this by**:
1. Integrating multi-source real-time and historical data into a unified risk model
2. Predicting cascading infrastructure disruptions 7–14 days ahead with quantified uncertainty
3. Explaining propagation paths through the infrastructure dependency graph
4. Recommending optimal interventions with evidence-backed cost/benefit analysis
5. Ensuring every output is traceable to a primary source or a tool call result

---

## Scope — What NEXUS Does

### In Scope (Phase 1)
- Per-plant outage risk probability with 95% prediction interval and lead time (7–14 days)
- Weather-driven risk features: rainfall accumulation, temperature, wind, flood extent
- Coal stock-driven risk features: days of stock, receipt rate, dispatch disruptions
- Transport disruption features: rail segment delays, road blockages
- Fixture/demo mode: full functionality without live API access
- FastAPI backend serving risk predictions
- Next.js dashboard: plant risk map of India

### In Scope (Phase 2)
- Infrastructure dependency graph (PostgreSQL/Neo4j)
- Cascade propagation scenario engine
- Scenario comparison UI

### In Scope (Phase 3)
- Agent orchestrator with RAG evidence layer
- Hallucination safeguard suite
- Evidence citation in every output

### In Scope (Phase 4)
- Intervention optimization formulation
- Human approval workflow
- Ablation study reproducibility

---

## Non-Goals (Never in Scope)

1. **Autonomous infrastructure control**: NEXUS never sends commands to SCADA, grid dispatch systems, or plant control systems. It is read-only.
2. **Real-time sub-minute latency**: Predictions are computed on daily/hourly cadence. Streaming millisecond telemetry is out of scope.
3. **Global infrastructure**: NEXUS is scoped to India's power sector (thermal plants, grid, coal supply chain). International assets are excluded.
4. **Financial trading signals**: NEXUS outputs are not designed for commodity trading or financial derivative instruments. Using them as such is a misuse.
5. **Autonomous agent actions**: No agent in NEXUS may take external actions (send emails, call APIs with side effects, modify databases) without explicit human approval.
6. **Perfect prediction**: NEXUS provides probabilistic predictions with uncertainty bounds. Claiming deterministic accuracy is a failure mode (FM-04).

---

## Stakeholders

| Role | Use of NEXUS |
|------|-------------|
| Grid operators (NLDC/SLDC) | 7–14 day risk horizon to pre-position generation reserves |
| Plant dispatch managers | Coal stock risk alerts, transport disruption warnings |
| Coal ministry analysts | Rake dispatch optimization under weather constraints |
| State DISCOM planners | Demand-side load management preparation |
| Research analysts | Scenario analysis, historical incident review |

---

## Success Criteria

Phase 1 is successful when:
- `make demo` exits 0 from a clean clone
- Top-10 at-risk plants are identified with realistic probability distributions
- The system operates fully in fixture mode (no live API required)
- All phase gates in `DONE.html` Section 2 are satisfied
