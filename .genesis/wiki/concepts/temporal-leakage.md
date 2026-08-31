# Temporal Leakage

**Definition**: Temporal leakage occurs when information from the future — relative to the prediction timestamp — appears in the training features of a model. It causes the model to learn patterns that cannot exist at inference time, producing artificially inflated evaluation metrics that do not transfer to real-world deployment.

## Why It Is Dangerous in NEXUS

NEXUS predicts infrastructure disruptions 7–14 days ahead. If a feature includes, for example, coal stock levels observed *after* a disruption event, the model appears to predict accurately but is actually reading the answer. When deployed, it cannot access those future observations, and performance collapses.

This is failure mode **FM-02** in `DONE.html`.

---

## Forms of Temporal Leakage

### 1. Row-level leakage (most common)
A SQL JOIN or DataFrame merge that does not filter by `observation_date <= as_of_date` includes rows from the future.

**Example**:
```python
# LEAKING — naive join includes all coal stock records
features = plant_df.merge(coal_stock_df, on="plant_id")

# CORRECT — point-in-time join
features = plant_df.merge(
    coal_stock_df[coal_stock_df["observation_date"] <= as_of_date],
    on="plant_id"
)
```

### 2. Target leakage
A feature that is causally downstream of the target is included. For example, using "outage duration" as a feature to predict "outage probability" — outage duration is only known after the outage.

### 3. Preprocessing leakage
Scaling or imputation computed on the full dataset (including the test set) before the train/test split. The scaler has seen test-set statistics.

**Correct approach**: Fit the scaler on the training set only. Transform val/test sets using the training-fitted scaler.

### 4. Split-randomization leakage
Using `train_test_split(shuffle=True)` on time-series data randomly assigns future rows to the training set. Forbidden — see Decision 003.

---

## Detection Test

The canonical leakage detection test for NEXUS:

```python
def check_no_leakage(features_df: pd.DataFrame, as_of_date: datetime) -> None:
    """
    Assert that no row in features_df has an observation_timestamp
    more recent than as_of_date.
    Raises AssertionError with row count if leakage is detected.
    """
    future_rows = features_df[features_df["observation_timestamp"] > as_of_date]
    if len(future_rows) > 0:
        raise AssertionError(
            f"Temporal leakage detected: {len(future_rows)} rows have "
            f"observation_timestamp > {as_of_date}. "
            f"First offending row: {future_rows.iloc[0].to_dict()}"
        )
```

This function must be called in:
1. `make features` — after feature extraction
2. `tests/features/test_no_leakage.py` — automated pytest
3. `make train` — before fitting the model

---

## Chronological Split Requirement

See Decision 003 (`/.genesis/decisions/003-time-based-splits-mandatory.md`).

```
Training:   observation_date < 2024-01-01
Validation: 2024-01-01 <= observation_date < 2024-07-01
Test:       observation_date >= 2024-07-01
```

All split dates are logged to MLflow. Any evaluation metric in MODEL_CARD.md must state which split it came from.

---

## Leakage Test Pattern (pytest)

```python
# tests/features/test_no_leakage.py
import pytest
from packages.features import extract_features
from datetime import datetime, timezone

AS_OF = datetime(2024, 1, 1, tzinfo=timezone.utc)

def test_no_future_observations_in_features():
    features = extract_features(as_of=AS_OF, plant_ids=["all"])
    future_rows = features[features["observation_timestamp"] > AS_OF]
    assert len(future_rows) == 0, (
        f"Temporal leakage: {len(future_rows)} rows have timestamps after {AS_OF}"
    )
```

**This test must exist and pass before M4 is marked complete.**
