"""NEXUS ML Training — Chronological Split and Model Training.

MANDATORY INVARIANT (INV-001 / Decision 003):
  All train/val/test splits are TIME-BASED (chronological).
  RANDOM SPLITS ARE FORBIDDEN.
  Violation = CI failure.

Target variable: CRITICAL_FUEL_RISK
  Binary: 1 if coal_stock_days < CRITICAL_THRESHOLD (7 days)
  within HORIZON_DAYS (7 days) from prediction_timestamp.

See MODEL_CARD.md for full documentation of assumptions.
"""

from __future__ import annotations

import json
import sys
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT))


# ─────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────

CRITICAL_THRESHOLD_DAYS = 7.0  # MODELING ASSUMPTION — see MODEL_CARD.md
HORIZON_DAYS = 7
TRAIN_FRACTION = 0.60
VAL_FRACTION = 0.20
# TEST_FRACTION = 0.20 (implied: latest 20%)


def chronological_split(
    records: list[dict[str, Any]],
    date_field: str = "as_of",
    train_frac: float = TRAIN_FRACTION,
    val_frac: float = VAL_FRACTION,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    datetime,
    datetime,
    datetime,
]:
    """Split records into train/val/test by chronological order.

    NEVER shuffles. Sorted by date_field ascending.
    Returns (train, val, test, train_end_date, val_start_date, test_start_date).

    INV-001: No future observation in training features.
    Decision 003: Time-based splits mandatory.
    """
    if not records:
        return [], [], [], datetime.now(tz=timezone.utc), datetime.now(tz=timezone.utc), datetime.now(tz=timezone.utc)

    # Sort chronologically — NEVER shuffle
    sorted_records = sorted(records, key=lambda r: r[date_field])
    n = len(sorted_records)

    train_end_idx = int(n * train_frac)
    val_end_idx = int(n * (train_frac + val_frac))

    train = sorted_records[:train_end_idx]
    val = sorted_records[train_end_idx:val_end_idx]
    test = sorted_records[val_end_idx:]

    def _get_date(r: dict[str, Any]) -> datetime:
        v = r[date_field]
        if isinstance(v, datetime):
            return v
        if isinstance(v, str):
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        raise ValueError(f"Cannot parse date: {v}")

    train_end_date = _get_date(train[-1]) if train else datetime.now(tz=timezone.utc)
    val_start_date = _get_date(val[0]) if val else train_end_date
    test_start_date = _get_date(test[0]) if test else val_start_date

    return train, val, test, train_end_date, val_start_date, test_start_date


def build_feature_matrix(
    rows: list[dict[str, Any]],
    feature_names: list[str],
) -> tuple[list[list[float]], list[int]]:
    """Convert feature rows to X (feature matrix) and y (labels).

    Missing features are imputed with column median (computed on this split only).
    """
    X_raw: list[list[float | None]] = []
    y: list[int] = []

    for row in rows:
        feats = row.get("features", {})
        target = row.get("target")
        if target is None:
            continue
        X_raw.append([feats.get(fn) for fn in feature_names])
        y.append(int(target))

    if not X_raw:
        return [], []

    # Compute medians per feature (on this split)
    n_features = len(feature_names)
    medians: list[float] = []
    for j in range(n_features):
        col_vals = [X_raw[i][j] for i in range(len(X_raw)) if X_raw[i][j] is not None]
        medians.append(float(np.median(col_vals)) if col_vals else 0.0)

    # Impute missing values with median
    X: list[list[float]] = [
        [float(v) if v is not None else medians[j] for j, v in enumerate(row)]
        for row in X_raw
    ]

    return X, y


from models.training.baselines import NEXUSLogisticRegression, NaiveBaseline


def compute_metrics(
    y_true: list[int],
    y_prob: list[float],
    threshold: float = 0.5,
) -> dict[str, float]:
    """Compute evaluation metrics without scikit-learn (for minimal dependencies).

    Computes: precision, recall, f1, roc_auc (trapezoidal), brier_score, pr_auc.
    """
    if not y_true:
        return {}

    n = len(y_true)
    y_pred = [1 if p >= threshold else 0 for p in y_prob]

    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    # Brier score
    brier = sum((y_true[i] - y_prob[i]) ** 2 for i in range(n)) / n

    # ROC-AUC (trapezoidal approximation)
    thresholds = sorted(set(y_prob), reverse=True)
    tprs = [0.0]
    fprs = [0.0]
    total_pos = sum(y_true)
    total_neg = n - total_pos

    for thr in thresholds:
        tp_t = sum(1 for yt, yp in zip(y_true, y_prob) if yt == 1 and yp >= thr)
        fp_t = sum(1 for yt, yp in zip(y_true, y_prob) if yt == 0 and yp >= thr)
        tprs.append(tp_t / total_pos if total_pos > 0 else 0.0)
        fprs.append(fp_t / total_neg if total_neg > 0 else 0.0)

    tprs.append(1.0)
    fprs.append(1.0)

    roc_auc = sum(
        (fprs[i + 1] - fprs[i]) * (tprs[i + 1] + tprs[i]) / 2
        for i in range(len(tprs) - 1)
    )

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "roc_auc": round(roc_auc, 4),
        "brier_score": round(brier, 4),
        "true_positives": tp,
        "false_positives": fp,
        "true_negatives": tn,
        "false_negatives": fn,
        "support_positive": total_pos,
        "support_negative": total_neg,
    }





def train_xgboost_model(
    X_train: list[list[float]],
    y_train: list[int],
    X_val: list[list[float]],
    y_val: list[int],
) -> Any:
    """Train classifier with class imbalance handling."""
    try:
        import xgboost as xgb
        pos_count = sum(y_train)
        neg_count = len(y_train) - pos_count
        scale_pos_weight = neg_count / pos_count if pos_count > 0 else 1.0

        X_train_np = np.array(X_train)
        y_train_np = np.array(y_train)
        X_val_np = np.array(X_val)
        y_val_np = np.array(y_val)

        model = xgb.XGBClassifier(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            early_stopping_rounds=20,
            random_state=42,
            verbosity=0,
        )
        model.fit(
            X_train_np,
            y_train_np,
            eval_set=[(X_val_np, y_val_np)],
            verbose=False,
        )
        return model
    except Exception:
        # Fallback to pure-NumPy Logistic Regression
        return train_logistic_regression(X_train, y_train)


def train_logistic_regression(
    X_train: list[list[float]],
    y_train: list[int],
) -> Any:
    """Train pure-NumPy logistic regression classifier."""
    X_train_np = np.array(X_train, dtype=float)
    y_train_np = np.array(y_train, dtype=float)
    model = NEXUSLogisticRegression(learning_rate=0.08, epochs=1500, l2_reg=0.005)
    model.fit(X_train_np, y_train_np)
    return model


def get_model_proba(model: Any, X: list[list[float]], feature_names: list[str]) -> list[float]:
    """Get probability predictions from a trained model."""
    if model is None:
        return [0.5] * len(X)

    X_np = np.array(X)
    if hasattr(model, "_nexus_scaler"):
        X_np = model._nexus_scaler.transform(X_np)  # type: ignore[attr-defined]

    try:
        proba = model.predict_proba(X_np)
        return [float(p[1]) for p in proba]
    except Exception:
        return [0.5] * len(X)


def log_to_mlflow(
    experiment_name: str,
    run_name: str,
    model: Any,
    params: dict[str, Any],
    metrics: dict[str, Any],
    artifact_dir: Path,
    feature_names: list[str],
) -> str:
    """Log a training run to MLflow. Returns run ID."""
    try:
        import mlflow

        mlflow.set_experiment(experiment_name)
        with mlflow.start_run(run_name=run_name) as run:
            mlflow.log_params(params)

            # Log all metric dictionaries (train, val, test prefixed)
            for metric_name, metric_value in metrics.items():
                if isinstance(metric_value, (int, float)):
                    mlflow.log_metric(metric_name, float(metric_value))

            mlflow.log_param("feature_names", ",".join(feature_names))
            mlflow.log_param("critical_threshold_days", CRITICAL_THRESHOLD_DAYS)
            mlflow.log_param("horizon_days", HORIZON_DAYS)

            # Save model
            if model is not None:
                try:
                    import xgboost as xgb
                    if isinstance(model, xgb.XGBClassifier):
                        mlflow.xgboost.log_model(model, "model")
                    else:
                        mlflow.sklearn.log_model(model, "model")
                except (ImportError, Exception) as e:
                    print(f"  WARN: Could not log model artifact: {e}")

            # Save feature names
            feature_file = artifact_dir / "feature_names.json"
            feature_file.write_text(json.dumps(feature_names))
            mlflow.log_artifact(str(feature_file))

            run_id = run.info.run_id
        return run_id

    except ImportError:
        print("WARN: MLflow not installed. Skipping experiment tracking.")
        return "no-mlflow"
    except Exception as e:
        print(f"WARN: MLflow logging failed: {e}")
        return "mlflow-error"


def run_training(args: argparse.Namespace) -> int:
    """Main training workflow."""
    from nexus.features.builder import FeatureBuilder
    from pipelines.ingestion.fixtures.generator import FIXTURE_PLANTS, FIXTURE_SEED

    print("=== NEXUS Phase 1 Training ===")
    print(f"Target: CRITICAL_FUEL_RISK (stock < {CRITICAL_THRESHOLD_DAYS} days in {HORIZON_DAYS} days)")
    print(f"Split: train={TRAIN_FRACTION:.0%} / val={VAL_FRACTION:.0%} / test=20%")
    print()

    data_dir = _REPO_ROOT / "data"
    artifact_dir = _REPO_ROOT / "models" / "artifacts"
    artifact_dir.mkdir(parents=True, exist_ok=True)

    # ─── Build dataset ────────────────────────────────────────────
    print("[1/5] Building feature dataset (this may take a moment)...")
    builder = FeatureBuilder(data_dir=data_dir)

    plant_ids = [p["id"] for p in FIXTURE_PLANTS]

    # Sample dates: every 7 days over training period
    start_date = datetime(2022, 2, 1, tzinfo=timezone.utc)
    end_date = datetime(2023, 11, 30, tzinfo=timezone.utc)
    current = start_date
    all_dates: list[datetime] = []
    while current <= end_date:
        all_dates.append(current)
        current += timedelta(days=7)

    # Build all feature rows
    all_rows_raw = builder.build_training_dataset(plant_ids=plant_ids, dates=all_dates)
    print(f"   -> {len(all_rows_raw)} training examples built (before split)")

    # Convert to serializable dicts for split
    all_rows = [
        {
            "plant_id": r.plant_id,
            "as_of": r.as_of_timestamp.isoformat(),
            "features": r.features,
            "target": r.target,
        }
        for r in all_rows_raw
    ]

    if len(all_rows) < 50:
        print("ERROR: Insufficient training data. Run `make ingest-fixtures` first.")
        return 1

    # ─── Chronological split ─────────────────────────────────────
    print("[2/5] Applying chronological split (INV-001, Decision 003)...")
    train_rows, val_rows, test_rows, train_end, val_start, test_start = chronological_split(
        all_rows, date_field="as_of"
    )
    print(f"   -> Train: {len(train_rows)} | Val: {len(val_rows)} | Test: {len(test_rows)}")
    print(f"   -> Train ends: {train_end.date()}")
    print(f"   -> Val starts: {val_start.date()}")
    print(f"   -> Test starts: {test_start.date()}")

    from nexus.features.metadata import FEATURE_NAMES
    feature_names = FEATURE_NAMES

    X_train, y_train = build_feature_matrix(train_rows, feature_names)
    X_val, y_val = build_feature_matrix(val_rows, feature_names)
    X_test, y_test = build_feature_matrix(test_rows, feature_names)

    pos_rate = sum(y_train) / len(y_train) if y_train else 0.0
    print(f"   -> Positive class rate (train): {pos_rate:.1%}")

    # ─── Train models ─────────────────────────────────────────────
    print("[3/5] Training models...")

    # Naive Baseline
    baseline = NaiveBaseline()
    baseline_proba_test = baseline.predict_proba(X_test, feature_names)
    baseline_metrics = compute_metrics(y_test, baseline_proba_test)
    print(f"   Naive Baseline: AUC={baseline_metrics.get('roc_auc', 0):.4f}, Brier={baseline_metrics.get('brier_score', 0):.4f}")

    # XGBoost
    model = train_xgboost_model(X_train, y_train, X_val, y_val)
    if model is None:
        model = train_logistic_regression(X_train, y_train)

    val_proba = get_model_proba(model, X_val, feature_names)
    test_proba = get_model_proba(model, X_test, feature_names)

    val_metrics = compute_metrics(y_val, val_proba)
    test_metrics = compute_metrics(y_test, test_proba)

    print(f"   Champion Model:  AUC={test_metrics.get('roc_auc', 0):.4f}, Brier={test_metrics.get('brier_score', 0):.4f}")

    # Calibration gate: must beat naive baseline Brier
    champion_brier = test_metrics.get("brier_score", 999)
    baseline_brier = baseline_metrics.get("brier_score", 999)
    calibration_pass = champion_brier <= baseline_brier

    # ─── Log to MLflow ────────────────────────────────────────────
    print("[4/5] Logging to MLflow...")
    import os
    experiment_name = os.environ.get("MLFLOW_EXPERIMENT_NAME", "nexus-risk-v1")
    model_type = "xgboost" if hasattr(model, "predict_proba") and "XGB" in str(type(model)) else "logistic_regression"

    flat_metrics: dict[str, Any] = {}
    for k, v in val_metrics.items():
        flat_metrics[f"val_{k}"] = v
    for k, v in test_metrics.items():
        flat_metrics[f"test_{k}"] = v
    for k, v in baseline_metrics.items():
        flat_metrics[f"baseline_{k}"] = v
    flat_metrics["calibration_beats_baseline"] = int(calibration_pass)
    flat_metrics["train_positive_rate"] = round(pos_rate, 4)

    params: dict[str, Any] = {
        "model_type": model_type,
        "train_end_date": train_end.date().isoformat(),
        "val_start_date": val_start.date().isoformat(),
        "test_start_date": test_start.date().isoformat(),
        "n_train": len(X_train),
        "n_val": len(X_val),
        "n_test": len(X_test),
        "critical_threshold_days": CRITICAL_THRESHOLD_DAYS,
        "horizon_days": HORIZON_DAYS,
        "data_mode": "fixture",  # INV-003
        "is_synthetic": True,
    }

    run_id = log_to_mlflow(
        experiment_name=experiment_name,
        run_name=f"phase1-{model_type}",
        model=model,
        params=params,
        metrics=flat_metrics,
        artifact_dir=artifact_dir,
        feature_names=feature_names,
    )
    print(f"   -> MLflow run: {run_id}")

    # ─── Save model artifact ─────────────────────────────────────
    print("[5/5] Saving model artifacts...")
    import pickle
    model_path = artifact_dir / "champion_model.pkl"
    with model_path.open("wb") as f:
        pickle.dump(model, f)

    meta_path = artifact_dir / "training_meta.json"
    training_meta = {
        "run_id": run_id,
        "model_type": model_type,
        "feature_names": feature_names,
        "train_end_date": train_end.isoformat(),
        "val_start_date": val_start.isoformat(),
        "test_start_date": test_start.isoformat(),
        "test_metrics": test_metrics,
        "val_metrics": val_metrics,
        "baseline_metrics": baseline_metrics,
        "calibration_beats_baseline": calibration_pass,
        "data_mode": "fixture",
        "is_synthetic": True,
        "trained_at": datetime.now(tz=timezone.utc).isoformat(),
    }
    meta_path.write_text(json.dumps(training_meta, indent=2))

    print()
    print("=== Training Complete ===")
    print(f"  Test AUC-ROC:  {test_metrics.get('roc_auc', 0):.4f}")
    print(f"  Test F1:       {test_metrics.get('f1', 0):.4f}")
    print(f"  Test Brier:    {test_metrics.get('brier_score', 0):.4f}")
    print(f"  Baseline Brier:{baseline_metrics.get('brier_score', 0):.4f}")
    print(f"  Calibration:   {'PASS' if calibration_pass else 'FAIL'}")
    print(f"  Model saved:   {model_path}")
    print(f"  Meta saved:    {meta_path}")
    print()
    print("NOTE: All metrics from synthetic fixture data. Not real-world performance.")
    print("See MODEL_CARD.md for methodology and assumptions.")

    return 0 if calibration_pass else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="NEXUS Phase 1 Training")
    parser.add_argument("--train-end", type=str, help="Training end date (YYYY-MM-DD)")
    parser.add_argument("--val-start", type=str, help="Validation start date (YYYY-MM-DD)")
    parser.add_argument("--val-end", type=str, help="Validation end date (YYYY-MM-DD)")
    parser.add_argument("--test-start", type=str, help="Test start date (YYYY-MM-DD)")
    args = parser.parse_args()
    return run_training(args)


if __name__ == "__main__":
    sys.exit(main())
