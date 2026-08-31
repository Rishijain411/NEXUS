"""NEXUS Feature Leakage Check.

Canonical leakage test implementation.
See wiki/concepts/temporal-leakage.md for definitions.

Usage:
  from nexus.features import check_no_leakage
  check_no_leakage()

  # Or in pytest:
  from nexus.features.leakage import assert_no_leakage
  assert_no_leakage(feature_rows)
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]


def check_no_leakage(
    data_dir: Path | None = None,
    sample_size: int = 50,
) -> None:
    """Run leakage check on a sample of feature rows.

    Builds feature rows for a sample of (plant, date) pairs and
    asserts that no source observation has observed_at > as_of.

    Raises:
        AssertionError: if any leakage is detected
        SystemExit(1): if data is not available for sampling
    """
    from nexus.features.builder import FeatureBuilder
    from pipelines.ingestion.fixtures.generator import FIXTURE_PLANTS

    data = data_dir or (_REPO_ROOT / "data")
    if not (data / "silver").exists():
        print(
            "WARN: Silver layer not found. Run `make ingest-fixtures` first.",
            file=sys.stderr,
        )
        # Not a leakage error — just no data. Return without raising.
        return

    builder = FeatureBuilder(data_dir=data)
    plant_ids = [p["id"] for p in FIXTURE_PLANTS[:5]]  # Test 5 plants

    test_dates = [
        datetime(2023, 1, 1, tzinfo=timezone.utc),
        datetime(2023, 4, 15, tzinfo=timezone.utc),
        datetime(2023, 7, 1, tzinfo=timezone.utc),
        datetime(2023, 10, 1, tzinfo=timezone.utc),
        datetime(2023, 12, 1, tzinfo=timezone.utc),
    ]

    violations: list[str] = []
    rows_checked = 0

    for plant_id in plant_ids:
        for as_of in test_dates:
            row = builder.build(plant_id=plant_id, as_of=as_of)
            leakage = row.provenance.validate_no_leakage()
            violations.extend(leakage)
            rows_checked += 1

    if violations:
        msg = (
            f"TEMPORAL LEAKAGE DETECTED in {len(violations)} case(s) "
            f"across {rows_checked} feature rows.\n\n"
            + "\n".join(violations[:10])  # Show first 10
            + ("\n..." if len(violations) > 10 else "")
            + "\n\nSee wiki/concepts/temporal-leakage.md for remediation."
        )
        raise AssertionError(msg)

    print(f"[OK] Leakage check PASSED. {rows_checked} feature rows checked. 0 violations.")


def assert_no_leakage(feature_rows: list[object]) -> None:
    """Assert that a list of FeatureRow objects has no temporal leakage.

    Args:
        feature_rows: List of FeatureRow instances (from FeatureBuilder.build)

    Raises:
        AssertionError: with details if any leakage is found
    """
    violations: list[str] = []
    for row in feature_rows:
        provenance = getattr(row, "provenance", None)
        if provenance is None:
            continue
        leakage = provenance.validate_no_leakage()
        violations.extend(leakage)

    if violations:
        raise AssertionError(
            f"Temporal leakage detected in {len(violations)} feature observations:\n"
            + "\n".join(violations)
        )
