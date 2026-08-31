# Cascading Risk

**Definition**: Cascading risk is the phenomenon where a disruption at one infrastructure node propagates through dependency relationships to affect downstream assets — often across different infrastructure domains (weather → transport → coal supply → power generation → grid stability).

## Why It Matters for NEXUS

A single heavy rainfall event in Jharkhand can: (1) flood a rail freight corridor, (2) delay coal rakes to a power plant, (3) exhaust that plant's coal stock over 4–7 days, (4) force a plant outage, (5) create a generation deficit in the state grid, (6) trigger load shedding in downstream industrial areas. NEXUS must model this entire chain — not just step 1.

---

## Graph Propagation Semantics

NEXUS represents infrastructure as a directed dependency graph:

```
Node: infrastructure asset (plant, substation, rail segment, coal mine, etc.)
Edge: dependency relationship — "Plant A depends on Rail Segment B for coal supply"
Edge weight: dependency strength (fraction of coal received via this route)
Edge latency: propagation delay (days from disruption at source to impact at sink)
```

### Propagation Algorithm (Phase 2)

Given a seed disruption `(node_id, disruption_type, severity, start_date)`:

1. Find all downstream nodes reachable from `node_id` via dependency edges
2. For each downstream node, compute impact as: `severity × edge_weight × (1 - mitigation_capacity)`
3. Apply edge latency to offset the impact date
4. Propagate transitively — a disrupted node becomes a secondary seed

This produces an **impact timeline**: for each downstream asset, when does impact arrive and how severe is it?

### Determinism Requirement

The same seed disruption with the same graph state must produce the same impact timeline. Non-determinism (e.g., from random sampling) is forbidden in the scenario engine. See INV-001.

---

## Correlation vs. Causation in Risk Scoring

**This distinction is critical for NEXUS — confusing the two is failure mode FM-03.**

| Concept | Definition | Example |
|---------|-----------|---------|
| **Correlation** | Two variables co-vary in historical data | High rainfall and plant outages occur together in monsoon months |
| **Causation** | One variable directly causes another via a mechanism | Flooding → rail disruption → coal shortage → outage |
| **Confounding** | A third variable causes both | Monsoon causes both heavy rain AND high electricity demand; demand doesn't cause rain |

### Risk Scoring Uses Correlation

The ML model (Phase 1) predicts outage probability from features. It is a correlational model — it finds patterns in historical data. It does not infer causal mechanisms.

**Do not claim the model identifies causes.** It identifies risk signals. Evidence of causation comes from the dependency graph and domain knowledge, not from feature importance scores.

### Cascade Propagation Uses Causal Structure

The cascade engine (Phase 2) uses the dependency graph — a causal model built from domain knowledge (engineering schematics, operating procedures) — to trace how disruptions propagate. This is not learned from data; it is encoded from subject-matter expertise.

**The two must not be conflated in any agent output or dashboard label.**

---

## Impact Graph vs. Causal Graph

| Graph Type | Edges Represent | How Built | When Used |
|-----------|----------------|-----------|-----------|
| **Impact Graph** | "Disruption at A affects B historically" | Learned from incident data | Risk scoring, correlation analysis |
| **Causal Graph** | "A disruption at A causes impact at B via mechanism M" | Encoded from domain knowledge | Cascade propagation, scenario engine |

NEXUS Phase 1 builds the impact graph (from historical data). Phase 2 builds the causal graph (from domain knowledge + CEA engineering data). Phase 3+ combines them.

---

## Propagation Test (Required in Phase 2)

```python
def test_cascade_determinism():
    seed = CascadeScenario(
        node_id="NTPC_VINDHYACHAL",
        disruption_type="COAL_SHORTAGE",
        severity=0.7,
        start_date=date(2024, 6, 15)
    )
    result_1 = run_cascade(seed, graph=FIXTURE_GRAPH)
    result_2 = run_cascade(seed, graph=FIXTURE_GRAPH)
    assert result_1 == result_2, "Cascade propagation is not deterministic"
```
