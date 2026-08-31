# Decision 003 — Time-Based Splits Mandatory

**Date**: 2026-08-31
**Status**: ACCEPTED — INVARIANT (cannot be overridden)
**Deciders**: Architecture agent (genesis)

## Context

NEXUS trains ML models on time-series data from infrastructure events. A random train/test split would allow future observations to appear in the training set when rows are shuffled — a form of temporal leakage (INV-001, FM-02) that produces optimistic metrics that do not generalize to real-world deployment.

## Decision

**All ML train/validation/test splits must be time-based (chronological) with explicit split dates.** Random splits are forbidden and will fail CI.

## Split Protocol

```
Training set:   observation_date < train_end_date
Validation set: val_start_date <= observation_date < val_end_date
Test set:       observation_date >= test_start_date
```

Where `train_end_date < val_start_date < test_start_date` — no overlap.

All split dates must be logged to MLflow as parameters: `train_end_date`, `val_start_date`, `val_end_date`, `test_start_date`.

## Rationale

1. **Temporal leakage prevention (INV-001)**: Random splits allow future-dated rows to appear in training. Time-based splits are the only correct approach for time-series data.
2. **Real-world generalization**: A model trained on data up to date T will be deployed at date T+n. The test set must represent this deployment scenario.
3. **Reproducibility**: Fixed split dates produce identical splits regardless of data order or random seed. No `random_state` parameter needed.
4. **Audit trail**: Logged split dates allow anyone to reproduce the exact training conditions from the MLflow artifact.

## Leakage Test (Mandatory)

```python
def test_no_temporal_leakage(features_df, split_date):
    train = features_df[features_df["observation_date"] < split_date]
    assert (train["observation_date"] < split_date).all(), "Temporal leakage detected"
```

This test must exist in `tests/` and must pass before M5 is marked complete.

## Consequences

- No `train_test_split(shuffle=True)` anywhere in the codebase. Enforced by `ruff` rule or `ast-grep` check.
- Walk-forward validation is the approved approach for hyperparameter tuning.
- Any evaluation metric in MODEL_CARD.md must state which split it was evaluated on.

## Alternatives Rejected

- **Random split with stratification**: Rejected — stratification does not prevent temporal leakage in time-series data.
- **K-fold cross-validation (random)**: Rejected — same reason. TimeSeriesSplit from scikit-learn is acceptable if splits are chronological.
