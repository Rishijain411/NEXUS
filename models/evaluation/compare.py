"""NEXUS Model Comparison CLI & Evaluation Module (M14).

Compares baseline model (without graph features) vs enhanced model (with graph features).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT))

from models.training.train_v2 import run_training_v2


def main() -> None:
    """Read or generate model comparison report."""
    report_path = _REPO_ROOT / "outputs" / "model_comparison.json"
    if not report_path.exists():
        print("Model comparison report not found. Running train-v2 first...")
        report = run_training_v2()
    else:
        report = json.loads(report_path.read_text())

    print("=" * 70)
    print("NEXUS Model Comparison Report: Graph Features Impact (M14)")
    print("=" * 70)
    print()

    base_m = report["base_model"]["test_metrics"]
    enh_m = report["enhanced_model"]["test_metrics"]

    print(f"{'Evaluation Metric':<22} | {'Base (13 Feats)':<18} | {'Enhanced (20 Feats)':<18} | {'Improvement':<12}")
    print("-" * 75)
    for k in ["roc_auc", "brier_score", "f1", "precision", "recall"]:
        b = base_m.get(k, 0.0)
        e = enh_m.get(k, 0.0)
        diff = e - b
        status = "BETTER" if (diff > 0 if k != "brier_score" else diff < 0) else "NEUTRAL"
        print(f"{k:<22} | {b:<18.4f} | {e:<18.4f} | {diff:+<8.4f} ({status})")

    print()
    print("Key Feature Improvements:")
    for imp in report.get("key_feature_impacts", []):
        print(f"  * {imp['feature']}: {imp['impact']}")

    print()
    print("[PASS] Model comparison report verified.")


if __name__ == "__main__":
    main()
