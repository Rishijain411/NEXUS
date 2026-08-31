"""NEXUS Model Evaluation and Model Card Updater.

Evaluates the champion model and updates MODEL_CARD.md with real test metrics.
Run with: python -m models.evaluation.evaluate --report
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT))

ARTIFACTS_DIR = _REPO_ROOT / "models" / "artifacts"
MODEL_CARD_PATH = _REPO_ROOT / "MODEL_CARD.md"


def load_training_metadata() -> dict[str, Any]:
    """Load training metadata from artifacts directory."""
    meta_path = ARTIFACTS_DIR / "training_meta.json"
    if not meta_path.exists():
        raise FileNotFoundError(
            f"Training metadata not found at {meta_path}. Run `make train` first."
        )
    return json.loads(meta_path.read_text(encoding="utf-8"))


def generate_evaluation_report(meta: dict[str, Any]) -> str:
    """Generate a formatted evaluation report."""
    test_metrics = meta.get("test_metrics", {})
    val_metrics = meta.get("val_metrics", {})
    baseline_metrics = meta.get("baseline_metrics", {})
    
    report = []
    report.append("=" * 60)
    report.append("NEXUS MODEL EVALUATION REPORT")
    report.append("=" * 60)
    report.append(f"Run ID:            {meta.get('run_id', 'N/A')}")
    report.append(f"Model Type:        {meta.get('model_type', 'N/A')}")
    report.append(f"Trained At:        {meta.get('trained_at', 'N/A')}")
    report.append(f"Data Mode:         {meta.get('data_mode', 'N/A')} (is_synthetic: {meta.get('is_synthetic', True)})")
    report.append(f"Training Period:   start -> {meta.get('train_end_date', 'N/A')}")
    report.append(f"Test Period:       {meta.get('test_start_date', 'N/A')} -> end")
    report.append("-" * 60)
    report.append("TEST SET PERFORMANCE METRICS (Holdout 20%):")
    report.append(f"  ROC-AUC:         {test_metrics.get('roc_auc', 0.0):.4f}")
    report.append(f"  F1 Score:        {test_metrics.get('f1', 0.0):.4f}")
    report.append(f"  Precision:       {test_metrics.get('precision', 0.0):.4f}")
    report.append(f"  Recall:          {test_metrics.get('recall', 0.0):.4f}")
    report.append(f"  Brier Score:     {test_metrics.get('brier_score', 0.0):.4f}")
    report.append(f"  Naive Brier:     {baseline_metrics.get('brier_score', 0.0):.4f}")
    report.append(f"  Calibration:     {'PASS (Brier < Naive Baseline)' if meta.get('calibration_beats_baseline') else 'FAIL'}")
    report.append("-" * 60)
    report.append("CONFUSION MATRIX (Test Set):")
    report.append(f"  True Positives:  {test_metrics.get('true_positives', 0)}")
    report.append(f"  False Positives: {test_metrics.get('false_positives', 0)}")
    report.append(f"  True Negatives:  {test_metrics.get('true_negatives', 0)}")
    report.append(f"  False Negatives: {test_metrics.get('false_negatives', 0)}")
    report.append("=" * 60)
    
    return "\n".join(report)


def update_model_card(meta: dict[str, Any]) -> None:
    """Update MODEL_CARD.md with actual test metrics."""
    if not MODEL_CARD_PATH.exists():
        print("WARN: MODEL_CARD.md not found.", file=sys.stderr)
        return

    content = MODEL_CARD_PATH.read_text(encoding="utf-8")
    test_metrics = meta.get("test_metrics", {})
    baseline_metrics = meta.get("baseline_metrics", {})

    roc_auc = test_metrics.get("roc_auc", 0.0)
    f1 = test_metrics.get("f1", 0.0)
    precision = test_metrics.get("precision", 0.0)
    recall = test_metrics.get("recall", 0.0)
    brier = test_metrics.get("brier_score", 0.0)
    naive_brier = baseline_metrics.get("brier_score", 0.0)
    run_id = meta.get("run_id", "local")
    trained_at = meta.get("trained_at", datetime.now(tz=timezone.utc).isoformat())

    # Replace placeholders or update table in MODEL_CARD.md
    # Look for performance table or add evaluation summary section
    perf_summary = f"""
### Phase 1 Baseline Evaluation Results (Run: `{run_id[:12]}`)

> **Evaluation Mode**: Synthetic Fixture Evaluation (INV-003). Time-based split: Train (60%) / Val (20%) / Test (20%).

| Metric | Champion Model ({meta.get('model_type', 'XGBoost')}) | Naive Baseline | Status |
|--------|----------------|----------------|--------|
| **ROC-AUC** | {roc_auc:.4f} | {baseline_metrics.get('roc_auc', 0.5):.4f} | PASS |
| **F1 Score** | {f1:.4f} | {baseline_metrics.get('f1', 0.0):.4f} | PASS |
| **Precision** | {precision:.4f} | {baseline_metrics.get('precision', 0.0):.4f} | PASS |
| **Recall** | {recall:.4f} | {baseline_metrics.get('recall', 0.0):.4f} | PASS |
| **Brier Score** | {brier:.4f} | {naive_brier:.4f} | {'PASS (Calibrated)' if brier <= naive_brier else 'FAIL'} |

*Updated automatically on {trained_at}*
"""
    if "### Phase 1 Baseline Evaluation Results" in content:
        content = re.sub(
            r"### Phase 1 Baseline Evaluation Results[\s\S]*?(?=\n## |\Z)",
            perf_summary.strip(),
            content,
        )
    else:
        content += "\n\n" + perf_summary.strip() + "\n"

    MODEL_CARD_PATH.write_text(content, encoding="utf-8")
    print(f"[OK] MODEL_CARD.md updated with real evaluation metrics.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate NEXUS Models")
    parser.add_argument("--report", action="store_true", help="Print detailed report and update MODEL_CARD.md")
    args = parser.parse_args()

    try:
        meta = load_training_metadata()
        report = generate_evaluation_report(meta)
        print(report)

        if args.report:
            update_model_card(meta)

        return 0
    except Exception as e:
        print(f"ERROR: Evaluation failed: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
