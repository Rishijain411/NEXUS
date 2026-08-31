# Point-in-Time (PIT) Correct Features

**Definition**: A feature value is **point-in-time correct** (PIT-correct) as of timestamp `T` if it was computed using only data that was observationally available before time `T`. No future observations, no look-ahead, no hindsight.

## Why PIT Correctness Matters for NEXUS

NEXUS trains on historical snapshots: "given what was known on day T, predict what will happen on day T+7 to T+14." If features for day T include observations from day T+3, the model learns from information it cannot have at inference time. PIT correctness is the operationalization of INV-001.

---

## What PIT-Correctness Means in Practice

For each training example `(entity_id, as_of_timestamp, target)`:

- **Correct**: All feature values for this row are from observations where `observation_timestamp < as_of_timestamp`
- **Incorrect (leaky)**: Any feature value is from an observation where `observation_timestamp >= as_of_timestamp`

**Example — Coal Stock Feature**:

```
Plant: NTPC_KORBA
as_of: 2024-03-15 00:00 UTC
Target: did_outage_occur_by_2024-03-22

CORRECT feature: coal_stock_days = 8.2  (observed 2024-03-14)
LEAKING feature:  coal_stock_days = 2.1  (observed 2024-03-17 — this is the future)
```

The leaking version tells the model the plant is almost out of coal — information it cannot have on March 15th.

---

## Naive SQL Joins Silently Leak

This is the most common source of temporal leakage in tabular ML:

```sql
-- LEAKING: returns the LATEST coal stock reading, which may be after as_of_date
SELECT p.plant_id, c.stock_days
FROM plants p
JOIN coal_stock c ON c.plant_id = p.plant_id
-- No date filter! Returns the most recent row, regardless of when it was observed.
```

```sql
-- CORRECT: returns the LATEST reading as of as_of_date
SELECT p.plant_id, c.stock_days
FROM plants p
JOIN LATERAL (
    SELECT stock_days
    FROM coal_stock
    WHERE plant_id = p.plant_id
      AND observation_date <= :as_of_date  -- <-- the PIT filter
    ORDER BY observation_date DESC
    LIMIT 1
) c ON true
```

The lateral join pattern is the canonical PIT-correct join in PostgreSQL.

---

## How Feast Enforces PIT Correctness

[Feast](https://feast.dev/) is the open-source feature store used in Phase 2+ of NEXUS. It enforces PIT correctness through **entity snapshots**:

1. Each feature view has a `timestamp_field` — the observation timestamp for that feature
2. At retrieval time, Feast is given an **entity DataFrame** with columns: `(entity_id, event_timestamp)`
3. Feast performs a **point-in-time join**: for each row in the entity DataFrame, it finds the most recent feature value where `timestamp_field <= event_timestamp`
4. This is equivalent to the SQL lateral join pattern above — but automated and auditable

**In Phase 1 (before Feast is introduced)**, this pattern must be implemented manually in `packages/features/`. The `check_no_leakage()` function enforces it at test time.

---

## Phase 1 Implementation Pattern

```python
# packages/features/pit.py

def get_latest_as_of(
    df: pd.DataFrame,
    timestamp_col: str,
    as_of: datetime,
    entity_col: str,
    value_col: str,
) -> pd.DataFrame:
    """
    Point-in-time correct latest value lookup.
    
    For each unique entity, returns the most recent value
    where timestamp_col <= as_of.
    
    Raises AssertionError if any returned row has timestamp > as_of.
    """
    pit_df = (
        df[df[timestamp_col] <= as_of]
        .sort_values(timestamp_col, ascending=False)
        .groupby(entity_col)
        .first()
        .reset_index()
        [[entity_col, value_col, timestamp_col]]
    )
    
    # INV-001 guard
    assert (pit_df[timestamp_col] <= as_of).all(), (
        f"PIT violation: rows with {timestamp_col} > {as_of} found after filtering"
    )
    
    return pit_df
```

---

## Why Naive `pd.merge` Is Forbidden

```python
# FORBIDDEN — merges all rows regardless of timestamp
merged = plants.merge(coal_stock, on="plant_id")

# REQUIRED — use get_latest_as_of() from packages/features/pit.py
coal_pit = get_latest_as_of(
    df=coal_stock,
    timestamp_col="observation_date",
    as_of=as_of_date,
    entity_col="plant_id",
    value_col="stock_days",
)
merged = plants.merge(coal_pit, on="plant_id", how="left")
```

**A ruff rule or ast-grep check should flag unguarded `.merge()` calls on time-series DataFrames in `packages/features/`.**

---

## References

- Feast documentation: https://docs.feast.dev/concepts/point-in-time-joins
- Decision 003: `/.genesis/decisions/003-time-based-splits-mandatory.md`
- Temporal leakage concept: `wiki/concepts/temporal-leakage.md`
