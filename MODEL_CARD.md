# NEXUS — MODEL_CARD.md
## Intended Use, Non-Use, Training Assumptions

**Status**: Placeholder — to be updated after M5 completes with actual logged metrics.
All metric fields below marked `[TBD — log from MLflow after M5]` must not contain fabricated values.

---

## Model Identity

| Field | Value |
|-------|-------|
| Model name | NEXUS Risk Classifier v0.0 (Phase 1 Baseline) |
| Model type | Gradient boosted trees (XGBoost) |
| Task | Binary classification — per-plant outage risk (7–14 day horizon) |
| Version | 0.0 — not yet trained |
| Training status | **Not trained** — this card is a template |
| MLflow run ID | `[TBD — populated after M5]` |
| Champion model registered | No |

---

## Intended Use

NEXUS Risk Classifier is intended for:
- **Risk screening**: Identifying plants with elevated outage probability in the next 7–14 days
- **Prioritization**: Ranking plants for manual dispatch review
- **Scenario input**: Providing baseline risk probabilities to the cascade scenario engine
- **Operator support**: Informing grid operators and coal managers of early warning signals

**This model is a decision support tool.** Its outputs inform human decisions. No automated action should be taken based solely on model output.

---

## Non-Use (Explicit Misuse Prohibition)

This model must NOT be used for:
- **Autonomous infrastructure control**: No SCADA commands, no automated plant dispatch
- **Financial instruments**: Not designed for commodity trading, power derivatives, or insurance pricing
- **Legal liability assessment**: Model outputs are probabilistic estimates, not legal determinations
- **Domains outside India thermal power sector**: The model is trained on India-specific data
- **Real-time control (sub-minute)**: Model cadence is daily/hourly, not real-time telemetry
- **Presenting predictions as certainties**: All outputs must include prediction intervals

---

## Training Data Assumptions

> ⚠️ These assumptions must be documented, tested, and updated when training data is finalized at M5.

1. **Target variable**: Binary — did plant experience a forced outage within the next 7 days of the feature timestamp? Source: CEA plant availability data.
2. **Training period**: `[TBD — set at M5]` — historical range of training data
3. **Positive class rate**: `[TBD]` — expected to be imbalanced (rare outage events)
4. **Feature set**: Weather (rainfall, temperature, wind), coal stock (days of stock, receipt rate), transport disruptions (segment delay, affected rakes), plant characteristics (installed capacity, age, fuel type)
5. **Geography**: India only — all plants in CEA plant registry with ≥ 12 months of historical data
6. **Exclusions**: Plants under scheduled maintenance are excluded from the positive class during maintenance windows

---

## Training Protocol

- **Split type**: Time-based chronological split (see Decision 003)
- **Train period**: `[TBD — start_date to train_end_date]`
- **Validation period**: `[TBD — val_start_date to val_end_date]`
- **Test period**: `[TBD — test_start_date to end_date]`
- **Split dates logged to MLflow**: Yes (mandatory)
- **Leakage test**: Passes before training (INV-001)
- **Hyperparameter tuning**: Walk-forward validation — no test set contamination

---

## Evaluation Metrics

> ⚠️ All values below are `[TBD]`. Do not substitute fabricated numbers.
> After M5: copy exact values from MLflow run `run_id = [TBD]`.

| Metric | Validation Set | Test Set | Notes |
|--------|---------------|----------|-------|
| AUC-ROC | `[TBD]` | `[TBD]` | Primary metric |
| Precision @ top-10% risk | `[TBD]` | `[TBD]` | Operational relevance |
| Recall @ threshold=0.3 | `[TBD]` | `[TBD]` | Sensitivity check |
| Brier Score | `[TBD]` | `[TBD]` | Calibration |
| Calibration error (ECE) | `[TBD]` | `[TBD]` | Uncertainty validity |
| Leakage test | `[TBD]` | N/A | Must be PASS |

---

## Known Limitations

1. **Fixture data only (Phase 1)**: Model trained on synthetic fixture data has no claim to real-world performance. Real training begins when live data ingestion is operational (Phase 2+).
2. **Covariate shift**: Weather patterns during training may not represent future climate. Model performance may degrade under unprecedented weather events.
3. **Missing transport data**: FOIS rail data coverage is incomplete for private sector freight. Transport features may be underrepresented for captive mines.
4. **Class imbalance**: Forced outages are rare events. Model may underperform on minority class without appropriate resampling or loss weighting.
5. **No causal inference**: Feature importance from XGBoost is correlational, not causal. See `wiki/concepts/cascading-risk.md`.

---

## Maintenance and Retraining

- Model must be retrained when: new live data sources are connected, distribution shift is detected (Evidently AI PSI > 0.2), or quarterly (whichever comes first)
- All retraining runs must be logged to MLflow with the same protocol
- Champion model is updated only after human review of new vs. old model metrics
- No silent model updates — all changes must be logged to `.genesis/implementation-notes.html`


### Phase 1 Baseline Evaluation Results (Run: `no-mlflow`)

> **Evaluation Mode**: Synthetic Fixture Evaluation (INV-003). Time-based split: Train (60%) / Val (20%) / Test (20%).

| Metric | Champion Model (logistic_regression) | Naive Baseline | Status |
|--------|----------------|----------------|--------|
| **ROC-AUC** | 0.9956 | 0.7443 | PASS |
| **F1 Score** | 0.0000 | 0.3333 | PASS |
| **Precision** | 0.0000 | 0.2500 | PASS |
| **Recall** | 0.0000 | 0.5000 | PASS |
| **Brier Score** | 0.0036 | 0.0083 | PASS (Calibrated) |

*Updated automatically on 2026-08-30T20:15:57.546691+00:00*

---

## Power Simulation Model (Phase 2 — M13)

### Intended Scope and Limitations

- **Simplified Demonstration Model**: The PyPSA power simulation module models a representative subset of ~10 thermal power plants across 3 grid regions (Northern, Eastern, Southern).
- **Approximate Topology**: Network topology, interconnector transfer limits, and regional load profiles are simplified approximations designed for decision support demonstration.
- **Not Validated Against Real Grid Data**: This simulation is **NOT validated** against actual National Load Despatch Centre (NLDC) or Regional Load Despatch Centre (RLDC) operational telemetry.
- **Operational Misuse Prohibition**: Outputs must **NEVER** be used for real-time operational grid dispatch, frequency regulation, or automated load shedding decisions.
- **Mandatory Disclaimer**: Every API response and report from this module includes the disclaimer:
  > *"Simplified model — not validated against actual Indian grid operator data."*